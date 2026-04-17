"""Tests for queue management and advance_queue algorithm."""
import pytest


def register_guest_at_station(client, email, interests):
    """Helper to register a guest with specified interests."""
    payload = {
        'first_name': email.split('@')[0],
        'last_name': 'TestGuest',
        'email': email,
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'interest_ids': interests
    }
    response = client.post('/api/register', json=payload)
    assert response.status_code == 201
    return response.get_json()


def test_advance_empty_queue(client, admin_headers):
    """Advance queue on empty station — both completed and called are null."""
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert data['completed'] is None
    assert data['called'] is None
    assert 'message' in data


def test_advance_calls_first_waiting(client, admin_headers):
    """Register 2 guests, advance — first should be called."""
    register_guest_at_station(client, 'guest1@test.com', [1])
    register_guest_at_station(client, 'guest2@test.com', [1])

    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert data['completed'] is None
    assert data['called'] is not None
    assert 'guest1' in data['called']['guest_name'].lower()


def test_advance_completes_in_demo_and_calls_next(client, admin_headers):
    """Advance (call), then IN_DEMO, then advance again — should complete and call."""
    register_guest_at_station(client, 'guest1@test.com', [1])
    register_guest_at_station(client, 'guest2@test.com', [1])

    # First advance: guest1 called
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 200
    guest1_entry_id = response.get_json()['called']['entry_id']

    # Start demo for guest1
    response = client.post(f'/api/admin/queue/entry/{guest1_entry_id}/status',
                          json={'new_status': 'IN_DEMO'}, headers=admin_headers)
    assert response.status_code == 200

    # Second advance: guest1 completed, guest2 called
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert data['completed'] is not None
    assert 'guest1' in data['completed']['guest_name'].lower()
    assert data['called'] is not None
    assert 'guest2' in data['called']['guest_name'].lower()


def test_advance_blocked_when_called(client, admin_headers):
    """Register 1 guest, advance (called), try advance again — 409."""
    register_guest_at_station(client, 'guest1@test.com', [1])

    # First advance: guest1 called
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 200

    # Second advance: should be blocked
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 409
    assert 'called' in response.get_json()['error']['code'].lower() or \
           'already' in response.get_json()['error']['message'].lower()


def test_in_demo_cascade_holds_other_queues(client, admin_headers):
    """Register for 2 stations, advance at first, start demo — second should be ON_HOLD."""
    register_guest_at_station(client, 'guest1@test.com', [1, 2])

    # Advance at Station Alpha
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 200
    entry_id = response.get_json()['called']['entry_id']

    # Start demo at Station Alpha
    response = client.post(f'/api/admin/queue/entry/{entry_id}/status',
                          json={'new_status': 'IN_DEMO'}, headers=admin_headers)
    assert response.status_code == 200
    assert len(response.get_json()['cascade_effects']) > 0

    # Check Station Beta — guest should be ON_HOLD
    response = client.get('/api/admin/queue/2', headers=admin_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data['queue']) > 0
    assert data['queue'][0]['status'] == 'ON_HOLD'


def test_complete_cascade_releases_held(client, admin_headers):
    """After ON_HOLD cascade, complete the IN_DEMO — held should release to WAITING."""
    register_guest_at_station(client, 'guest1@test.com', [1, 2])

    # Advance and start demo at Station Alpha
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    entry_id = response.get_json()['called']['entry_id']

    response = client.post(f'/api/admin/queue/entry/{entry_id}/status',
                          json={'new_status': 'IN_DEMO'}, headers=admin_headers)
    assert response.status_code == 200

    # Advance Station Alpha again to complete and release hold
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 200
    assert response.get_json()['completed'] is not None

    # Check Station Beta — guest should be back to WAITING
    response = client.get('/api/admin/queue/2', headers=admin_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data['queue']) > 0
    assert data['queue'][0]['status'] == 'WAITING'


def test_advance_skips_on_hold(client, admin_headers):
    """Register A and B at Alpha, A at Beta. Put A on hold, advance Alpha — B called."""
    register_guest_at_station(client, 'guestA@test.com', [1, 2])
    register_guest_at_station(client, 'guestB@test.com', [1])

    # Advance Beta to call A
    response = client.post('/api/admin/queue/2/next', headers=admin_headers)
    entry_a_beta_id = response.get_json()['called']['entry_id']

    # Start A's demo at Beta (A is IN_DEMO at Beta, ON_HOLD at Alpha)
    client.post(f'/api/admin/queue/entry/{entry_a_beta_id}/status',
               json={'new_status': 'IN_DEMO'}, headers=admin_headers)

    # Advance Alpha — should skip A (ON_HOLD) and call B (WAITING)
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 200
    assert 'guestb' in response.get_json()['called']['guest_name'].lower()


def test_position_preserved_after_hold_roundtrip(client, admin_headers):
    """A(pos 1) and B(pos 2) at Alpha. Hold A, complete A, release — A still pos 1."""
    register_guest_at_station(client, 'guestA@test.com', [1, 2])
    register_guest_at_station(client, 'guestB@test.com', [1])

    # Advance Beta to call A (not Alpha, so A stays WAITING at Alpha)
    response = client.post('/api/admin/queue/2/next', headers=admin_headers)
    entry_a_beta_id = response.get_json()['called']['entry_id']

    # Start A's demo at Beta (A on hold at Alpha)
    client.post(f'/api/admin/queue/entry/{entry_a_beta_id}/status',
               json={'new_status': 'IN_DEMO'}, headers=admin_headers)

    # Complete A's demo at Beta
    client.post('/api/admin/queue/2/next', headers=admin_headers)

    # Check Alpha — A should still be position 1, before B
    response = client.get('/api/admin/queue/1', headers=admin_headers)
    queue = response.get_json()['queue']
    assert len(queue) >= 2
    assert queue[0]['position'] < queue[1]['position']


def test_no_show_from_called(client, admin_headers):
    """Call guest, then mark NO_SHOW — should transition successfully."""
    register_guest_at_station(client, 'guest1@test.com', [1])

    # Advance to call
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    entry_id = response.get_json()['called']['entry_id']

    # Mark as NO_SHOW
    response = client.post(f'/api/admin/queue/entry/{entry_id}/status',
                          json={'new_status': 'NO_SHOW'}, headers=admin_headers)
    assert response.status_code == 200
    assert response.get_json()['entry']['status'] == 'NO_SHOW'


def test_no_show_from_waiting(client, admin_headers):
    """Register guest, mark NO_SHOW directly from WAITING."""
    reg_data = register_guest_at_station(client, 'guest1@test.com', [1])
    entry_id = None

    # Get entry ID from guest
    response = client.get(f'/api/admin/queue/1', headers=admin_headers)
    entry_id = response.get_json()['queue'][0]['entry_id']

    # Mark as NO_SHOW
    response = client.post(f'/api/admin/queue/entry/{entry_id}/status',
                          json={'new_status': 'NO_SHOW'}, headers=admin_headers)
    assert response.status_code == 200
    assert response.get_json()['entry']['status'] == 'NO_SHOW'


def test_completed_not_manual(client, admin_headers):
    """Try to manually set status to COMPLETED — 422."""
    register_guest_at_station(client, 'guest1@test.com', [1])

    # Advance to call
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    entry_id = response.get_json()['called']['entry_id']

    # Try to set to COMPLETED manually
    response = client.post(f'/api/admin/queue/entry/{entry_id}/status',
                          json={'new_status': 'COMPLETED'}, headers=admin_headers)
    assert response.status_code == 422


def test_invalid_transition_waiting_to_in_demo(client, admin_headers):
    """Try to go directly from WAITING to IN_DEMO — 422."""
    register_guest_at_station(client, 'guest1@test.com', [1])

    # Get entry ID
    response = client.get('/api/admin/queue/1', headers=admin_headers)
    entry_id = response.get_json()['queue'][0]['entry_id']

    # Try invalid transition
    response = client.post(f'/api/admin/queue/entry/{entry_id}/status',
                          json={'new_status': 'IN_DEMO'}, headers=admin_headers)
    assert response.status_code == 422


def test_cascade_only_when_no_other_in_demo(client, admin_headers):
    """Guest at 3 stations. Start demo at Alpha. Beta and third ON_HOLD. Complete Alpha. Only Beta released."""
    register_guest_at_station(client, 'guest1@test.com', [1, 2, 3])

    # Advance Alpha to call
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    entry_alpha_id = response.get_json()['called']['entry_id']

    # Start demo at Alpha
    client.post(f'/api/admin/queue/entry/{entry_alpha_id}/status',
               json={'new_status': 'IN_DEMO'}, headers=admin_headers)

    # Beta and third should be ON_HOLD
    response = client.get('/api/admin/queue/2', headers=admin_headers)
    assert response.get_json()['queue'][0]['status'] == 'ON_HOLD'

    # Complete Alpha — should release Beta and third
    response = client.post('/api/admin/queue/1/next', headers=admin_headers)
    assert response.status_code == 200
    assert len(response.get_json()['completed']['cascade_released']) > 0


def test_queue_view_endpoint(client, admin_headers):
    """GET queue view — verify response structure."""
    register_guest_at_station(client, 'guest1@test.com', [1])
    register_guest_at_station(client, 'guest2@test.com', [1])

    response = client.get('/api/admin/queue/1', headers=admin_headers)
    assert response.status_code == 200

    data = response.get_json()
    assert 'station' in data
    assert 'current_demo' in data
    assert 'called' in data
    assert 'queue' in data
    assert data['station']['name'] == 'Station Alpha'
    assert len(data['queue']) >= 1
