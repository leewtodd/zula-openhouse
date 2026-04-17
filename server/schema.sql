-- SQLite schema for Zula Open House event app

CREATE TABLE IF NOT EXISTS guests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT,
    email_consent BOOLEAN NOT NULL DEFAULT 0,
    referral_source TEXT,
    is_existing_client INTEGER NOT NULL DEFAULT 0,
    brought_friend INTEGER NOT NULL DEFAULT 0,
    registered_at DATETIME NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS demo_stations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    estimated_demo_minutes INTEGER NOT NULL DEFAULT 15,
    is_active BOOLEAN NOT NULL DEFAULT 1,
    display_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS interest_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL UNIQUE,
    description TEXT,
    display_order INTEGER NOT NULL DEFAULT 0,
    station_id INTEGER,
    FOREIGN KEY (station_id) REFERENCES demo_stations(id)
);

CREATE TABLE IF NOT EXISTS interest_selections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id INTEGER NOT NULL,
    interest_id INTEGER NOT NULL,
    has_demo BOOLEAN NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (guest_id) REFERENCES guests(id),
    FOREIGN KEY (interest_id) REFERENCES interest_categories(id),
    UNIQUE(guest_id, interest_id)
);

CREATE TABLE IF NOT EXISTS queue_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id INTEGER NOT NULL,
    station_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'WAITING'
        CHECK(status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD', 'COMPLETED', 'NO_SHOW')),
    position INTEGER NOT NULL,
    created_at DATETIME NOT NULL DEFAULT (datetime('now')),
    called_at DATETIME,
    completed_at DATETIME,
    FOREIGN KEY (guest_id) REFERENCES guests(id),
    FOREIGN KEY (station_id) REFERENCES demo_stations(id),
    UNIQUE(guest_id, station_id)
);

CREATE INDEX IF NOT EXISTS idx_queue_station_status ON queue_entries(station_id, status, position);
CREATE INDEX IF NOT EXISTS idx_queue_guest_status ON queue_entries(guest_id, status);
CREATE INDEX IF NOT EXISTS idx_guests_email ON guests(email);
