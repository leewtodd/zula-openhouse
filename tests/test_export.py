"""Tests for CSV export functionality."""


def test_csv_export_includes_new_columns(client, admin_headers):
    """CSV export contains is_existing_client, brought_friend, raffle_entries columns
    with correct values computed for a mix of guest states."""
    # Guest A: existing client, did not bring a friend -> raffle_entries = 1
    client.post('/api/register', json={
        'first_name': 'Alice', 'last_name': 'Existing',
        'email': 'alice_ec@example.com',
        'email_consent': True,
        'is_existing_client': True,
        'brought_friend': False,
        'interest_ids': []
    })
    # Guest B: new client, brought a friend -> raffle_entries = 3
    client.post('/api/register', json={
        'first_name': 'Bob', 'last_name': 'Newfriend',
        'email': 'bob_bf@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': True,
        'referral_source': 'Social Media',
        'interest_ids': []
    })
    # Guest C: new client, alone -> raffle_entries = 1
    client.post('/api/register', json={
        'first_name': 'Cara', 'last_name': 'Alone',
        'email': 'cara_alone@example.com',
        'email_consent': True,
        'is_existing_client': False,
        'brought_friend': False,
        'referral_source': 'Drove By',
        'interest_ids': []
    })

    resp = client.get('/api/admin/export', headers=admin_headers)
    assert resp.status_code == 200
    csv_text = resp.data.decode()
    lines = csv_text.strip().split('\n')
    header = lines[0]

    assert 'is_existing_client' in header
    assert 'brought_friend' in header
    assert 'raffle_entries' in header

    # Find rows by email and verify raffle_entries
    rows = [line for line in lines[1:] if line]
    alice_row = next(r for r in rows if 'alice_ec@example.com' in r)
    bob_row = next(r for r in rows if 'bob_bf@example.com' in r)
    cara_row = next(r for r in rows if 'cara_alone@example.com' in r)

    # Parse CSV: use csv.reader on a single row for correctness with commas
    import csv
    import io
    alice_fields = next(csv.reader(io.StringIO(alice_row)))
    bob_fields = next(csv.reader(io.StringIO(bob_row)))
    cara_fields = next(csv.reader(io.StringIO(cara_row)))
    header_fields = next(csv.reader(io.StringIO(header)))

    ec_idx = header_fields.index('is_existing_client')
    bf_idx = header_fields.index('brought_friend')
    raffle_idx = header_fields.index('raffle_entries')

    # Alice: existing client, no friend, 1 entry
    assert alice_fields[ec_idx] == '1'
    assert alice_fields[bf_idx] == '0'
    assert alice_fields[raffle_idx] == '1'

    # Bob: not existing, brought friend, 3 entries
    assert bob_fields[ec_idx] == '0'
    assert bob_fields[bf_idx] == '1'
    assert bob_fields[raffle_idx] == '3'

    # Cara: not existing, no friend, 1 entry
    assert cara_fields[ec_idx] == '0'
    assert cara_fields[bf_idx] == '0'
    assert cara_fields[raffle_idx] == '1'
