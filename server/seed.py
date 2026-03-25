"""Seed script for interest categories and demo stations."""
import sys
from server.db import get_db

DEMO_STATIONS = [
    ("TED Hair Restoration", "Alma TED for non-invasive hair restoration", 20, 1),
    ("Anti-Aging & Skin Rejuvenation", "Opus & Harmony for fine lines and wrinkles", 15, 2),
    ("Body Contouring", "Accent Prime body sculpting", 15, 3),
    ("HydraFacial", "Deep clean, hydrate, glow", 15, 4),
    ("Injectables Consultation", "Botox, fillers, and facial balancing with Dr. Todd", 10, 5),
]

INTEREST_CATEGORIES = [
    ("Hair Restoration", "Restore thicker, healthier hair", 1, "TED Hair Restoration"),
    ("Anti-Aging & Skin Rejuvenation", "Turn back the clock on fine lines and wrinkles", 2, "Anti-Aging & Skin Rejuvenation"),
    ("Acne & Scarring", "Clear skin, fade scars", 3, None),
    ("Body Contouring", "Sculpt and tone without surgery", 4, "Body Contouring"),
    ("Injectables", "Botox, fillers, and facial balancing", 5, "Injectables Consultation"),
    ("HydraFacial & Spa Services", "Deep clean, hydrate, glow", 6, "HydraFacial"),
    ("Laser Hair Removal", "Smooth skin, no razors", 7, None),
]


def seed_db(db):
    """Seed database with initial demo stations and interest categories."""
    # Seed demo stations (idempotent)
    for name, description, minutes, order in DEMO_STATIONS:
        db.execute(
            """INSERT OR IGNORE INTO demo_stations
               (name, description, estimated_demo_minutes, display_order)
               VALUES (?, ?, ?, ?)""",
            (name, description, minutes, order)
        )

    # Seed interest categories (idempotent)
    for label, description, order, station_name in INTEREST_CATEGORIES:
        station_id = None
        if station_name:
            result = db.execute(
                "SELECT id FROM demo_stations WHERE name = ?",
                (station_name,)
            ).fetchone()
            if result:
                station_id = result[0]

        db.execute(
            """INSERT OR IGNORE INTO interest_categories
               (label, description, display_order, station_id)
               VALUES (?, ?, ?, ?)""",
            (label, description, order, station_id)
        )

    db.commit()


if __name__ == "__main__":
    # Allow running as: python3 -m server.seed
    from server.app import create_app
    app = create_app()
    with app.app_context():
        db = get_db()
        seed_db(db)
        print("Seed data loaded successfully!")
