"""Tests for admin CRUD operations."""
import pytest


def test_create_station(client, admin_headers):
    """Create a new demo station."""
    payload = {
        'name': 'New Station',
        'description': 'A new demo station',
        'estimated_demo_minutes': 20,
        'is_active': True
    }

    response = client.post('/api/admin/stations', json=payload, headers=admin_headers)
    assert response.status_code == 201

    data = response.get_json()
    assert data['name'] == 'New Station'
    assert data['estimated_demo_minutes'] == 20


def test_create_station_duplicate_name(client, admin_headers):
    """Create station with duplicate name — 409."""
    payload = {
        'name': 'Station Alpha',  # Already exists in seed
        'estimated_demo_minutes': 20
    }

    response = client.post('/api/admin/stations', json=payload, headers=admin_headers)
    assert response.status_code == 409


def test_list_stations(client, admin_headers):
    """List all stations — verify structure."""
    response = client.get('/api/admin/stations', headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert 'stations' in data
    assert len(data['stations']) >= 3


def test_update_station(client, admin_headers):
    """Update a station."""
    payload = {
        'estimated_demo_minutes': 25
    }

    response = client.put('/api/admin/stations/1', json=payload, headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert data['estimated_demo_minutes'] == 25


def test_delete_station_without_queue(client, admin_headers):
    """Delete a station with no queue entries."""
    # Create a new station
    payload = {
        'name': 'Deletable Station',
        'estimated_demo_minutes': 15
    }
    response = client.post('/api/admin/stations', json=payload, headers=admin_headers)
    station_id = response.get_json()['id']

    # Delete it
    response = client.delete(f'/api/admin/stations/{station_id}', headers=admin_headers)
    assert response.status_code == 200
    assert response.get_json()['deleted'] is True


def test_delete_station_with_queue(client, admin_headers):
    """Try to delete a station with active queue entries — 409."""
    # Register a guest at Station Alpha
    reg_payload = {
        'first_name': 'Test',
        'last_name': 'Guest',
        'email': 'test@test.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'interest_ids': [1]  # Interest A at Station Alpha
    }
    client.post('/api/register', json=reg_payload)

    # Try to delete Station Alpha
    response = client.delete('/api/admin/stations/1', headers=admin_headers)
    assert response.status_code == 409


def test_create_interest(client, admin_headers):
    """Create a new interest category."""
    payload = {
        'label': 'New Interest',
        'description': 'A new interest',
        'station_id': 1
    }

    response = client.post('/api/admin/interests', json=payload, headers=admin_headers)
    assert response.status_code == 201

    data = response.get_json()
    assert data['label'] == 'New Interest'
    assert data['station'] is not None


def test_create_interest_duplicate_label(client, admin_headers):
    """Create interest with duplicate label — 409."""
    payload = {
        'label': 'Interest A',  # Already exists
    }

    response = client.post('/api/admin/interests', json=payload, headers=admin_headers)
    assert response.status_code == 409


def test_list_interests(client, admin_headers):
    """List all interests — verify structure."""
    response = client.get('/api/admin/interests', headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert 'interests' in data
    assert len(data['interests']) >= 3


def test_update_interest(client, admin_headers):
    """Update an interest."""
    payload = {
        'description': 'Updated description'
    }

    response = client.put('/api/admin/interests/1', json=payload, headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert data['description'] == 'Updated description'


def test_delete_interest_no_selections(client, admin_headers):
    """Delete an interest with no guest selections."""
    # Create a new interest
    payload = {
        'label': 'Deletable Interest'
    }
    response = client.post('/api/admin/interests', json=payload, headers=admin_headers)
    interest_id = response.get_json()['id']

    # Delete it
    response = client.delete(f'/api/admin/interests/{interest_id}', headers=admin_headers)
    assert response.status_code == 200
    assert response.get_json()['deleted'] is True
    assert 'warning' not in response.get_json()


def test_delete_interest_with_selections(client, admin_headers):
    """Delete an interest with guest selections — should succeed with warning."""
    # Register a guest with Interest A
    reg_payload = {
        'first_name': 'Test',
        'last_name': 'Guest',
        'email': 'test@test.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'interest_ids': [1]  # Interest A
    }
    client.post('/api/register', json=reg_payload)

    # Delete Interest A
    response = client.delete('/api/admin/interests/1', headers=admin_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert data['deleted'] is True
    assert 'warning' in data


def test_list_guests(client, admin_headers):
    """List all guests."""
    # Register a guest first
    reg_payload = {
        'first_name': 'Alice',
        'last_name': 'Wonderland',
        'email': 'alice@test.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False
    }
    client.post('/api/register', json=reg_payload)

    response = client.get('/api/admin/guests', headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert 'guests' in data
    assert len(data['guests']) >= 1


def test_list_guests_with_search(client, admin_headers):
    """Search guests by name."""
    # Register a guest
    reg_payload = {
        'first_name': 'Charlie',
        'last_name': 'Brown',
        'email': 'charlie@test.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False
    }
    client.post('/api/register', json=reg_payload)

    # Search for "Charlie"
    response = client.get('/api/admin/guests?search=Charlie', headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert len(data['guests']) >= 1
    assert any('Charlie' in g['first_name'] for g in data['guests'])


def test_create_guest_admin(client, admin_headers):
    """Admin manually registers a guest."""
    payload = {
        'first_name': 'Admin',
        'last_name': 'Registered',
        'email': 'admin.reg@test.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False
    }

    response = client.post('/api/admin/guests', json=payload, headers=admin_headers)
    assert response.status_code == 201

    data = response.get_json()
    assert data['guest']['first_name'] == 'Admin'


def test_update_guest(client, admin_headers):
    """Update a guest's details."""
    # Register a guest
    reg_payload = {
        'first_name': 'Original',
        'last_name': 'Name',
        'email': 'original@test.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False
    }
    response = client.post('/api/register', json=reg_payload)
    guest_id = response.get_json()['guest']['id']

    # Update guest
    update_payload = {
        'first_name': 'Updated'
    }
    response = client.put(f'/api/admin/guests/{guest_id}', json=update_payload, headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert data['first_name'] == 'Updated'


def test_update_guest_email_uniqueness(client, admin_headers):
    """Try to change guest email to one that already exists — 409."""
    # Register two guests
    client.post('/api/register', json={
        'first_name': 'Guest', 'last_name': 'One',
        'email': 'guest1@test.com', 'email_consent': True,
        'is_existing_client': False, 'brought_friend': False
    })
    response = client.post('/api/register', json={
        'first_name': 'Guest', 'last_name': 'Two',
        'email': 'guest2@test.com', 'email_consent': True,
        'is_existing_client': False, 'brought_friend': False
    })
    guest2_id = response.get_json()['guest']['id']

    # Try to change guest2 email to guest1's email
    response = client.put(f'/api/admin/guests/{guest2_id}',
                         json={'email': 'guest1@test.com'}, headers=admin_headers)
    assert response.status_code == 409


def test_add_guest_to_queue(client, admin_headers):
    """Manually add a guest to a station queue."""
    # Register a guest
    reg_payload = {
        'first_name': 'Queue',
        'last_name': 'Guest',
        'email': 'queue@test.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False
    }
    response = client.post('/api/register', json=reg_payload)
    guest_id = response.get_json()['guest']['id']

    # Add to queue at Station Beta
    response = client.post(f'/api/admin/guests/{guest_id}/add-to-queue',
                          json={'station_id': 2}, headers=admin_headers)
    assert response.status_code == 201

    data = response.get_json()
    assert data['queue_entry']['station_name'] == 'Station Beta'


def test_add_guest_to_queue_already_queued(client, admin_headers):
    """Try to add guest to queue where they're already queued — 409."""
    # Register a guest at Station Beta
    reg_payload = {
        'first_name': 'Already',
        'last_name': 'Queued',
        'email': 'already@test.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'interest_ids': [2]  # Interest B at Station Beta
    }
    response = client.post('/api/register', json=reg_payload)
    guest_id = response.get_json()['guest']['id']

    # Try to add to queue at Station Beta again
    response = client.post(f'/api/admin/guests/{guest_id}/add-to-queue',
                          json={'station_id': 2}, headers=admin_headers)
    assert response.status_code == 409


def test_admin_auth_required(client):
    """Endpoints without PIN should return 401."""
    response = client.get('/api/admin/stations')
    assert response.status_code == 401

    response = client.post('/api/admin/stations', json={'name': 'Test'})
    assert response.status_code == 401


def test_admin_auth_wrong_pin(client):
    """Wrong PIN should return 401."""
    headers = {'X-Admin-Pin': 'wrong-pin', 'Content-Type': 'application/json'}
    response = client.get('/api/admin/stations', headers=headers)
    assert response.status_code == 401


def test_stats_endpoint(client, admin_headers):
    """Get stats endpoint."""
    # Register some guests
    client.post('/api/register', json={
        'first_name': 'Stats', 'last_name': 'Guest',
        'email': 'stats@test.com', 'email_consent': True,
        'is_existing_client': False, 'brought_friend': False,
        'interest_ids': [1], 'referral_source': 'Friend/Family'
    })

    response = client.get('/api/admin/stats', headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert 'total_registrations' in data
    assert 'registrations_by_interest' in data
    assert 'queue_depths' in data


def test_export_endpoint(client, admin_headers):
    """Export CSV endpoint."""
    # Register a guest
    client.post('/api/register', json={
        'first_name': 'Export', 'last_name': 'Guest',
        'email': 'export@test.com', 'email_consent': True,
        'is_existing_client': False, 'brought_friend': False,
        'interest_ids': [1]
    })

    response = client.get('/api/admin/export', headers=admin_headers)
    assert response.status_code == 200
    assert 'text/csv' in response.content_type
    assert b'Export' in response.data  # Guest first name should be in CSV

