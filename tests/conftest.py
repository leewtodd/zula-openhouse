"""pytest fixtures for Zula Open House tests."""
import pytest
import os
from server.app import create_app
from server.db import get_db, init_db


@pytest.fixture
def app(tmp_path):
    """Create and configure a new app instance for each test."""
    os.environ['ADMIN_PIN'] = 'test-pin-1234'
    # Use a file-based database in a temporary directory for tests
    # (not ':memory:' because multiple connections would create separate databases)
    test_db_path = str(tmp_path / 'test.db')
    app = create_app(test_config={
        'DATABASE_PATH': test_db_path,
        'TESTING': True,
    })

    with app.app_context():
        init_db()
        _seed_test_data()
        get_db().commit()

    yield app


@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()


@pytest.fixture
def admin_headers():
    """Headers with valid admin PIN."""
    return {
        'X-Admin-Pin': 'test-pin-1234',
        'Content-Type': 'application/json'
    }


@pytest.fixture
def seed_data(app):
    """Fixture to explicitly re-seed within a test context."""
    db = get_db()
    _seed_test_data()
    db.commit()
    return db


def _seed_test_data():
    """Seed minimal test data: demo stations and interest categories."""
    db = get_db()

    # Create demo stations (idempotent)
    db.execute("""
        INSERT OR IGNORE INTO demo_stations (name, description, estimated_demo_minutes, is_active, display_order)
        VALUES ('Station Alpha', 'Test station A', 15, 1, 1)
    """)
    db.execute("""
        INSERT OR IGNORE INTO demo_stations (name, description, estimated_demo_minutes, is_active, display_order)
        VALUES ('Station Beta', 'Test station B', 10, 1, 2)
    """)
    db.execute("""
        INSERT OR IGNORE INTO demo_stations (name, description, estimated_demo_minutes, is_active, display_order)
        VALUES ('Station Inactive', 'Inactive station', 15, 0, 3)
    """)

    # Create interest categories: 2 with demo stations, 1 without (idempotent)
    db.execute("""
        INSERT OR IGNORE INTO interest_categories (label, description, display_order, station_id)
        VALUES ('Interest A', 'Has demo at Alpha', 1, 1)
    """)
    db.execute("""
        INSERT OR IGNORE INTO interest_categories (label, description, display_order, station_id)
        VALUES ('Interest B', 'Has demo at Beta', 2, 2)
    """)
    db.execute("""
        INSERT OR IGNORE INTO interest_categories (label, description, display_order, station_id)
        VALUES ('Interest C', 'No demo', 3, NULL)
    """)

