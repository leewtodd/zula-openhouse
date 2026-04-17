"""Tests for guest registration endpoints."""
import json
import pytest


def test_register_success(client):
    """Register with valid data, demo and non-demo interests."""
    payload = {
        'first_name': 'Jane',
        'last_name': 'Smith',
        'email': 'jane@example.com',
        'phone': '2565551234',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'referral_source': 'Social Media',
        'interest_ids': [1, 2, 3]  # 1=Interest A (demo), 2=Interest B (demo), 3=Interest C (no demo)
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 201

    data = response.get_json()
    assert 'guest' in data
    assert data['guest']['first_name'] == 'Jane'
    assert data['guest']['last_name'] == 'Smith'
    assert 'raffle_entered' in data
    assert data['raffle_entered'] is True
    assert len(data['interests']) == 3
    assert len(data['queue_entries']) == 2  # Only demo interests get queue entries


def test_register_no_interests(client):
    """Register with no interests selected."""
    payload = {
        'first_name': 'John',
        'last_name': 'Doe',
        'email': 'john@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 201

    data = response.get_json()
    assert len(data['interests']) == 0
    assert len(data['queue_entries']) == 0


def test_register_duplicate_email(client):
    """Register twice with same email — second should be 409."""
    payload = {
        'first_name': 'Alice',
        'last_name': 'Green',
        'email': 'alice@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False
    }

    # First registration
    response = client.post('/api/register', json=payload)
    assert response.status_code == 201

    # Second registration with same email
    response = client.post('/api/register', json=payload)
    assert response.status_code == 409
    data = response.get_json()
    assert data['error']['code'] == 'DUPLICATE_EMAIL'


def test_register_missing_first_name(client):
    """Omit first_name — should be 422."""
    payload = {
        'last_name': 'Smith',
        'email': 'test@example.com',
        'email_consent': True
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 422
    data = response.get_json()
    assert data['error']['code'] == 'VALIDATION_ERROR'


def test_register_missing_email(client):
    """Omit email — should be 422."""
    payload = {
        'first_name': 'John',
        'last_name': 'Smith',
        'email_consent': True
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 422


def test_register_invalid_email_format(client):
    """Send invalid email format — should be 422."""
    payload = {
        'first_name': 'John',
        'last_name': 'Smith',
        'email': 'notanemail',
        'email_consent': True
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 422


def test_register_invalid_phone(client):
    """Send invalid phone (too short) — should be 422."""
    payload = {
        'first_name': 'John',
        'last_name': 'Smith',
        'email': 'john@example.com',
        'phone': '123',  # Too short
        'email_consent': True
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 422


def test_register_email_consent_false(client):
    """Send email_consent: false — should be 422."""
    payload = {
        'first_name': 'John',
        'last_name': 'Smith',
        'email': 'john@example.com',
        'email_consent': False
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 422
    data = response.get_json()
    assert 'email_consent' in data['error'].get('details', {})


def test_register_email_consent_missing(client):
    """Omit email_consent — should be 422."""
    payload = {
        'first_name': 'John',
        'last_name': 'Smith',
        'email': 'john@example.com'
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 422


def test_register_invalid_referral_source(client):
    """Send invalid referral_source — should be 422."""
    payload = {
        'first_name': 'John',
        'last_name': 'Smith',
        'email': 'john@example.com',
        'email_consent': True,
        'referral_source': 'TikTok'  # Invalid
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 422


def test_register_invalid_interest_id(client):
    """Send non-existent interest_id — should be 422."""
    payload = {
        'first_name': 'John',
        'last_name': 'Smith',
        'email': 'john@example.com',
        'email_consent': True,
        'interest_ids': [999]  # Non-existent
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 422


def test_register_position_sequential(client):
    """Register 3 guests with same demo interest — verify positions 1, 2, 3."""
    guests = []
    for i in range(3):
        payload = {
            'first_name': f'Guest{i}',
            'last_name': f'Last{i}',
            'email': f'guest{i}@example.com',
            'email_consent': True,
            'is_existing_client': False,
            'brought_friend': False,
            'interest_ids': [1]  # Interest A at Station Alpha
        }
        response = client.post('/api/register', json=payload)
        assert response.status_code == 201
        guests.append(response.get_json())

    # Verify positions
    assert guests[0]['queue_entries'][0]['position_in_queue'] == 1
    assert guests[1]['queue_entries'][0]['position_in_queue'] == 2
    assert guests[2]['queue_entries'][0]['position_in_queue'] == 3


def test_register_inactive_station_no_queue(client):
    """Select interest linked to inactive station — no QueueEntry created."""
    payload = {
        'first_name': 'John',
        'last_name': 'Smith',
        'email': 'john@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'interest_ids': [3]  # Interest C: no station
    }

    response = client.post('/api/register', json=payload)
    assert response.status_code == 201
    data = response.get_json()
    assert len(data['queue_entries']) == 0


def test_interests_endpoint(client):
    """GET /api/interests — verify all categories with correct has_demo."""
    response = client.get('/api/interests')
    assert response.status_code == 200

    data = response.get_json()
    interests = data['interests']

    # Should have 3 interests
    assert len(interests) >= 3

    # Interest A should have has_demo=true, Interest C should have has_demo=false
    interest_a = next((i for i in interests if i['label'] == 'Interest A'), None)
    interest_c = next((i for i in interests if i['label'] == 'Interest C'), None)

    assert interest_a is not None
    assert interest_a['has_demo'] is True
    assert interest_c is not None
    assert interest_c['has_demo'] is False


def test_register_with_brought_friend_true_stores_1(client):
    """brought_friend: true persists brought_friend = 1 in DB."""
    resp = client.post('/api/register', json={
        'first_name': 'Friend',
        'last_name': 'Bringer',
        'email': 'friend_bringer@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': True,
        'referral_source': 'Social Media',
        'interest_ids': []
    })
    assert resp.status_code == 201

    from server.db import get_db
    db = get_db()
    guest = db.execute(
        "SELECT brought_friend FROM guests WHERE email = ?",
        ('friend_bringer@example.com',)
    ).fetchone()
    assert guest['brought_friend'] == 1


def test_register_existing_client_nulls_referral_source(client):
    """is_existing_client: true causes referral_source to be stored as NULL even if sent."""
    resp = client.post('/api/register', json={
        'first_name': 'Existing',
        'last_name': 'Client',
        'email': 'existing_client@example.com',
        'email_consent': True,
        'is_existing_client': True,
        'brought_friend': False,
        'referral_source': 'Social Media',  # should be ignored
        'interest_ids': []
    })
    assert resp.status_code == 201

    from server.db import get_db
    db = get_db()
    guest = db.execute(
        "SELECT is_existing_client, referral_source FROM guests WHERE email = ?",
        ('existing_client@example.com',)
    ).fetchone()
    assert guest['is_existing_client'] == 1
    assert guest['referral_source'] is None


def test_register_missing_is_existing_client_returns_422(client):
    """Omit is_existing_client — should be 422."""
    resp = client.post('/api/register', json={
        'first_name': 'Missing',
        'last_name': 'Existing',
        'email': 'missing_existing@example.com',
        'email_consent': True,
        'brought_friend': False,
        'interest_ids': []
    })
    assert resp.status_code == 422
    data = resp.get_json()
    assert 'is_existing_client' in data['error'].get('details', {})


def test_register_missing_brought_friend_returns_422(client):
    """Omit brought_friend — should be 422."""
    resp = client.post('/api/register', json={
        'first_name': 'Missing',
        'last_name': 'Friend',
        'email': 'missing_friend@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'interest_ids': []
    })
    assert resp.status_code == 422
    data = resp.get_json()
    assert 'brought_friend' in data['error'].get('details', {})


def test_register_rejects_im_a_zula_client_referral_source(client):
    """The legacy referral_source 'I'm a Zula Client' is no longer accepted."""
    resp = client.post('/api/register', json={
        'first_name': 'Legacy',
        'last_name': 'Client',
        'email': 'legacy_client@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'referral_source': "I'm a Zula Client",
        'interest_ids': []
    })
    assert resp.status_code == 422


def test_backfill_sets_is_existing_client_for_existing_zula_clients(app):
    """Simulate legacy guest row and verify backfill sets is_existing_client = 1."""
    from server.db import get_db, _apply_migrations
    with app.app_context():
        db = get_db()
        # Insert a legacy guest with the pre-migration referral_source value
        db.execute(
            """INSERT INTO guests (first_name, last_name, email, email_consent, referral_source, is_existing_client)
               VALUES (?, ?, ?, ?, ?, ?)""",
            ('Legacy', 'Guest', 'legacy@example.com', 1, "I'm a Zula Client", 0)
        )
        db.commit()
        # Run migrations (idempotent)
        _apply_migrations(db)
        row = db.execute(
            "SELECT is_existing_client FROM guests WHERE email = ?",
            ('legacy@example.com',)
        ).fetchone()
        assert row['is_existing_client'] == 1


def test_register_response_includes_queue_positions_for_demo_interests(client):
    """Register with a demo-backed interest — response includes queue_entries
    with station_name, position_in_queue, and estimated_wait_minutes.
    This is the contract consumed by the Confirmation screen."""
    resp = client.post('/api/register', json={
        'first_name': 'Queue',
        'last_name': 'Test',
        'email': 'queue_test@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'referral_source': 'Google',
        'interest_ids': [1]  # Interest A at Station Alpha (has demo)
    })
    assert resp.status_code == 201
    data = resp.get_json()
    assert 'queue_entries' in data
    assert isinstance(data['queue_entries'], list)
    assert len(data['queue_entries']) == 1

    entry = data['queue_entries'][0]
    assert 'station_name' in entry
    assert 'position_in_queue' in entry
    assert 'estimated_wait_minutes' in entry
    assert entry['position_in_queue'] >= 1

    # Confirmation screen also needs guest.first_name for the headline
    assert data['guest']['first_name'] == 'Queue'


def test_queue_status_endpoint(client):
    """Register guest, then GET /api/queue/status/<id> — verify response."""
    # Register a guest
    payload = {
        'first_name': 'Bob',
        'last_name': 'Johnson',
        'email': 'bob@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'interest_ids': [1, 2]  # Both have demos
    }

    reg_response = client.post('/api/register', json=payload)
    assert reg_response.status_code == 201
    guest_id = reg_response.get_json()['guest']['id']

    # Get queue status
    response = client.get(f'/api/queue/status/{guest_id}')
    assert response.status_code == 200

    data = response.get_json()
    assert data['guest_name'] == 'Bob Johnson'
    assert len(data['queue_entries']) == 2
    assert data['queue_entries'][0]['position_in_queue'] == 1
    assert data['queue_entries'][0]['estimated_wait_minutes'] == 0

