"""Management CLI for Zula Open House."""
import os
import sys
import shutil
from datetime import datetime


def guest_count():
    """Print total registered guests."""
    from server.app import create_app
    app = create_app()
    with app.app_context():
        from server.db import get_db
        db = get_db()
        count = db.execute("SELECT COUNT(*) as cnt FROM guests").fetchone()['cnt']
        print(f"Total registered guests: {count}")


def clear_guests():
    """Clear all guest data (registrations, queue entries, interest selections) but preserve stations and interest categories. Requires --confirm flag."""
    if '--confirm' not in sys.argv:
        print("⚠️  This will DELETE ALL GUEST DATA (registrations, queue entries, interest selections).")
        print("   Stations and interest categories will NOT be affected.")
        print("   Run with --confirm to proceed.")
        sys.exit(1)

    from server.app import create_app
    app = create_app()
    with app.app_context():
        from server.db import get_db
        db = get_db()
        db.execute("DELETE FROM queue_entries")
        db.execute("DELETE FROM interest_selections")
        db.execute("DELETE FROM guests")
        db.commit()
        print("✅ All guest data cleared. Stations and interest categories preserved.")


def reset_db():
    """Drop all data, re-init schema, re-seed. Requires --confirm flag."""
    if '--confirm' not in sys.argv:
        print("⚠️  This will DELETE ALL DATA. Run with --confirm to proceed.")
        sys.exit(1)

    from server.app import create_app
    app = create_app()
    with app.app_context():
        from server.db import get_db, init_db
        from server.seed import seed_db
        db = get_db()
        # Drop all tables
        tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        for table in tables:
            db.execute(f"DROP TABLE IF EXISTS {table['name']}")
        db.commit()
        # Re-init and re-seed
        init_db()
        db = get_db()
        seed_db(db)
        print("✅ Database reset and re-seeded.")


def backup_db():
    """Copy database to timestamped backup file."""
    from server.app import create_app
    app = create_app()
    db_path = app.config.get('DATABASE_PATH', 'openhouse.db')

    if not os.path.exists(db_path):
        print(f"❌ Database not found at {db_path}")
        sys.exit(1)

    backup_dir = os.path.dirname(db_path) or '.'
    timestamp = datetime.now().strftime('%Y-%m-%d-%H%M%S')
    backup_path = os.path.join(backup_dir, f"backup-{timestamp}.db")
    shutil.copy2(db_path, backup_path)
    print(f"✅ Backup created: {backup_path}")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 manage.py [guest-count|clear-guests|reset-db|backup-db]")
        sys.exit(1)

    command = sys.argv[1]
    if command == 'guest-count':
        guest_count()
    elif command == 'clear-guests':
        clear_guests()
    elif command == 'reset-db':
        reset_db()
    elif command == 'backup-db':
        backup_db()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
