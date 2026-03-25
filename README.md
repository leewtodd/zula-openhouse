# Zula Open House Event App

A standalone event app for Zula Modern Med Spa's annual open house (April 25, 2026).

## Technology Stack

- **Backend**: Flask 3.1+ with SQLite
- **Frontend**: React 18+ with Vite 5+, Tailwind CSS 3+
- **Deployment**: Fly.io with Docker

## Project Structure

- `server/` — Flask application, routes, services, middleware
- `client/` — React frontend, components, pages, styles
- `tests/` — pytest test suite

## Development

### Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd client && npm install
```

### Running Locally

Start both servers:
```bash
make dev
```

This will:
- Start Flask backend on http://localhost:8001
- Start Vite dev server on http://localhost:5173

### Database

Initialize database:
```bash
make init-db
```

Seed demo data:
```bash
make seed
```

### Testing

Run the test suite:
```bash
make test
```

### Building for Production

Build the frontend:
```bash
make build
```

This outputs to `server/static/` for Flask to serve.

## Deployment

Deploy to Fly.io:
```bash
make deploy
```

## Environment Variables

Copy `.env.example` to `.env` and configure:

```
ADMIN_PIN=1234
DATABASE_PATH=./openhouse.db
FLASK_ENV=development
ERROR_DETAIL_LEVEL=verbose
```
