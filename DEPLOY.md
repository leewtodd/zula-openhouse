# Zula Open House — Deployment Runbook

## Production URL
- **App:** https://welcome.zulamodernmedspa.com
- **Fly.io fallback:** https://zula-openhouse.fly.dev
- **Health check:** https://welcome.zulamodernmedspa.com/api/health

## First-Time Setup

### 1. Install Fly CLI
```bash
brew install flyctl
fly auth login
```

### 2. Create Fly.io App
```bash
cd /Users/leetodd/Desktop/Projects/zula-openhouse
fly apps create zula-openhouse
```

### 3. Create Persistent Volume (Atlanta region)
```bash
fly volumes create openhouse_data --region atl --size 1 --app zula-openhouse
```

### 4. Deploy
```bash
fly deploy --app zula-openhouse
```

### 5. Verify
```bash
fly status --app zula-openhouse
curl https://zula-openhouse.fly.dev/api/health
```

### 6. DNS Setup (GoDaddy)
Add these records for `welcome.zulamodernmedspa.com`:

First, get the IP addresses:
```bash
fly ips list --app zula-openhouse
```

Then add DNS records at GoDaddy:

| Type | Name | Value |
|------|------|-------|
| A | welcome | <IPv4 from fly ips list> |
| AAAA | welcome | <IPv6 from fly ips list> |

After DNS propagates (5-30 min):
```bash
fly certs add welcome.zulamodernmedspa.com --app zula-openhouse
```

Verify SSL:
```bash
fly certs show welcome.zulamodernmedspa.com --app zula-openhouse
```

### 7. Generate QR Code
Use any QR generator (e.g., qr-code-generator.com) with:
- URL: `https://welcome.zulamodernmedspa.com`
- Size: Large enough for print (300+ DPI)
- Save as PNG for signage

## Subsequent Deploys

```bash
cd /Users/leetodd/Desktop/Projects/zula-openhouse
git checkout main
fly deploy --app zula-openhouse
```

## Common Operations

### Check status
```bash
fly status --app zula-openhouse
```

### View logs
```bash
fly logs --app zula-openhouse
```

### SSH into container
```bash
fly ssh console --app zula-openhouse
```

### Guest count
```bash
fly ssh console --app zula-openhouse -C "python manage.py guest-count"
```

### Backup database
```bash
fly ssh console --app zula-openhouse -C "python manage.py backup-db"
```

### Reset database (DESTRUCTIVE)
```bash
fly ssh console --app zula-openhouse -C "python manage.py reset-db --confirm"
```

### Download database locally
```bash
fly ssh sftp get /data/openhouse.db ./openhouse-prod-backup.db --app zula-openhouse
```

## Rollback

```bash
fly releases --app zula-openhouse
# Find the last good release
fly deploy --image registry.fly.io/zula-openhouse:deployment-PREVIOUS_ID --app zula-openhouse
```

## Event Day Checklist

- [ ] Verify app is running: `curl https://welcome.zulamodernmedspa.com/api/health`
- [ ] Reset database to clean state: `fly ssh console -C "python manage.py reset-db --confirm" --app zula-openhouse`
- [ ] Verify seed data loaded: `fly ssh console -C "python manage.py guest-count" --app zula-openhouse` (should be 0)
- [ ] Test registration flow on phone
- [ ] Test admin login at `/admin` with PIN 9852
- [ ] Test queue board at `/queue`
- [ ] Print QR codes for signage
- [ ] Brief staff on PIN and queue workflow

## Architecture Notes

- **SQLite** on persistent volume — single-writer, perfect for <300 guests
- **Single Gunicorn worker** — required for SQLite (no concurrent write locking)
- **No external database** — everything is self-contained on the volume
- **Admin PIN** — set in fly.toml env vars, not Fly.io secrets
