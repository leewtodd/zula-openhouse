"""Admin guest management endpoints."""
import re
import uuid
from flask import Blueprint, request, jsonify
from server.db import get_db
from server.middleware.auth import require_admin_pin
from server.routes.registration import register_guest

guests_bp = Blueprint('admin_guests', __name__, url_prefix='/api/admin')


def error_response(code, message, status_code, details=None):
    """Create standard error response."""
    resp = {
        "error": {
            "code": code,
            "message": message,
            "request_id": str(uuid.uuid4())
        }
    }
    if details:
        resp["error"]["details"] = details
    return jsonify(resp), status_code


@guests_bp.route('/guests', methods=['GET'])
@require_admin_pin
def list_guests():
    """List guests with optional search."""
    search = request.args.get('search', '').strip()
    db = get_db()

    if search:
        query = """SELECT g.id, g.first_name, g.last_name, g.email, g.phone, g.referral_source, g.registered_at,
                          g.is_existing_client, g.brought_friend,
                          (SELECT COUNT(*) FROM interest_selections WHERE guest_id = g.id) as interest_count,
                          (SELECT COUNT(*) FROM queue_entries WHERE guest_id = g.id AND status = 'COMPLETED') as demos_completed,
                          (SELECT COUNT(*) FROM queue_entries WHERE guest_id = g.id AND status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')) as demos_pending
                   FROM guests g
                   WHERE g.first_name LIKE ? OR g.last_name LIKE ? OR g.email LIKE ?
                   ORDER BY g.registered_at DESC"""
        search_term = f"%{search}%"
        guests = db.execute(query, (search_term, search_term, search_term)).fetchall()
    else:
        query = """SELECT g.id, g.first_name, g.last_name, g.email, g.phone, g.referral_source, g.registered_at,
                          g.is_existing_client, g.brought_friend,
                          (SELECT COUNT(*) FROM interest_selections WHERE guest_id = g.id) as interest_count,
                          (SELECT COUNT(*) FROM queue_entries WHERE guest_id = g.id AND status = 'COMPLETED') as demos_completed,
                          (SELECT COUNT(*) FROM queue_entries WHERE guest_id = g.id AND status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')) as demos_pending
                   FROM guests g
                   ORDER BY g.registered_at DESC"""
        guests = db.execute(query).fetchall()

    result = []
    for guest in guests:
        queued = db.execute(
            "SELECT station_id FROM queue_entries WHERE guest_id = ? AND status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')",
            (guest['id'],)
        ).fetchall()
        result.append({
            'id': guest['id'],
            'first_name': guest['first_name'],
            'last_name': guest['last_name'],
            'email': guest['email'],
            'phone': guest['phone'],
            'referral_source': guest['referral_source'],
            'is_existing_client': guest['is_existing_client'],
            'brought_friend': guest['brought_friend'],
            'registered_at': guest['registered_at'],
            'interest_count': guest['interest_count'],
            'demos_completed': guest['demos_completed'],
            'demos_pending': guest['demos_pending'],
            'queued_station_ids': [row['station_id'] for row in queued]
        })

    return jsonify({'guests': result}), 200


@guests_bp.route('/guests', methods=['POST'])
@require_admin_pin
def create_guest():
    """Manually register a guest (same logic as public registration)."""
    data = request.get_json() or {}
    db = get_db()

    result, error_info = register_guest(data, db)

    if error_info[0]:
        code, details, status = error_info
        if code == 'DUPLICATE_EMAIL':
            return error_response('DUPLICATE_EMAIL',
                'This email is already registered. Please check in with a staff member if you need to update your selections.',
                409)
        elif code == 'VALIDATION_ERROR':
            return error_response('VALIDATION_ERROR', 'Validation failed', 422, details)
        else:
            return error_response('ERROR', details, status)

    return jsonify(result), 201


@guests_bp.route('/guests/<int:guest_id>', methods=['PUT'])
@require_admin_pin
def update_guest(guest_id):
    """Update a guest record (partial update)."""
    data = request.get_json() or {}
    db = get_db()

    guest = db.execute(
        "SELECT * FROM guests WHERE id = ?",
        (guest_id,)
    ).fetchone()

    if not guest:
        return error_response('NOT_FOUND', 'Guest not found.', 404)

    errors = {}

    first_name = data.get('first_name')
    if first_name is not None:
        first_name = first_name.strip()
        if not first_name:
            errors['first_name'] = 'first_name cannot be empty.'
        elif len(first_name) > 50:
            errors['first_name'] = 'first_name cannot exceed 50 characters.'

    last_name = data.get('last_name')
    if last_name is not None:
        last_name = last_name.strip()
        if not last_name:
            errors['last_name'] = 'last_name cannot be empty.'
        elif len(last_name) > 50:
            errors['last_name'] = 'last_name cannot exceed 50 characters.'

    email = data.get('email')
    if email is not None:
        email = email.strip().lower()
        if not email:
            errors['email'] = 'email cannot be empty.'
        else:
            # Check uniqueness
            existing = db.execute(
                "SELECT id FROM guests WHERE LOWER(email) = LOWER(?) AND id != ?",
                (email, guest_id)
            ).fetchone()
            if existing:
                return error_response('CONFLICT', 'Email belongs to another guest.', 409)

    phone = data.get('phone')
    if phone is not None:
        phone = phone.strip()
        if phone:
            # Validate format
            digits_only = re.sub(r'\D', '', phone)
            if len(digits_only) < 10 or len(digits_only) > 15:
                errors['phone'] = 'Phone must be 10-15 digits.'
            else:
                phone = digits_only
        else:
            phone = None

    # is_existing_client / brought_friend are optional for admin updates
    is_existing_client = data.get('is_existing_client', None)
    if is_existing_client is not None and is_existing_client is not True and is_existing_client is not False:
        errors['is_existing_client'] = 'is_existing_client must be true or false.'

    brought_friend = data.get('brought_friend', None)
    if brought_friend is not None and brought_friend is not True and brought_friend is not False:
        errors['brought_friend'] = 'brought_friend must be true or false.'

    if errors:
        return error_response('VALIDATION_ERROR', 'Validation failed.', 422, errors)

    # Build update values
    update_first = first_name if first_name is not None else guest['first_name']
    update_last = last_name if last_name is not None else guest['last_name']
    update_email = email if email is not None else guest['email']
    update_phone = phone if (phone is not None or ('phone' in data and data['phone'] is None)) else guest['phone']

    # is_existing_client / brought_friend: preserve prior value if not sent
    update_existing_client = (
        1 if is_existing_client else 0
    ) if is_existing_client is not None else guest['is_existing_client']
    update_brought_friend = (
        1 if brought_friend else 0
    ) if brought_friend is not None else guest['brought_friend']

    # If setting is_existing_client = true, null out referral_source
    if is_existing_client is True:
        update_referral = None
    else:
        update_referral = guest['referral_source']

    try:
        db.execute(
            """UPDATE guests SET first_name = ?, last_name = ?, email = ?, phone = ?,
                                 is_existing_client = ?, brought_friend = ?, referral_source = ?
               WHERE id = ?""",
            (update_first, update_last, update_email, update_phone,
             update_existing_client, update_brought_friend, update_referral, guest_id)
        )
        db.commit()

        updated = db.execute(
            "SELECT * FROM guests WHERE id = ?",
            (guest_id,)
        ).fetchone()

        return jsonify({
            'id': updated['id'],
            'first_name': updated['first_name'],
            'last_name': updated['last_name'],
            'email': updated['email'],
            'phone': updated['phone'],
            'referral_source': updated['referral_source'],
            'is_existing_client': updated['is_existing_client'],
            'brought_friend': updated['brought_friend'],
            'registered_at': updated['registered_at']
        }), 200
    except Exception as e:
        db.rollback()
        return error_response('ERROR', str(e), 500)


@guests_bp.route('/guests/<int:guest_id>/add-to-queue', methods=['POST'])
@require_admin_pin
def add_guest_to_queue(guest_id):
    """Add a guest to a station queue."""
    data = request.get_json() or {}
    db = get_db()

    guest = db.execute(
        "SELECT * FROM guests WHERE id = ?",
        (guest_id,)
    ).fetchone()

    if not guest:
        return error_response('NOT_FOUND', 'Guest not found.', 404)

    station_id = data.get('station_id')

    station = db.execute(
        "SELECT * FROM demo_stations WHERE id = ?",
        (station_id,)
    ).fetchone()

    if not station:
        return error_response('NOT_FOUND', 'Station not found.', 404)

    # Check if guest is already queued for this station
    existing = db.execute(
        "SELECT id FROM queue_entries WHERE guest_id = ? AND station_id = ?",
        (guest_id, station_id)
    ).fetchone()

    if existing:
        return error_response('CONFLICT', 'Guest is already queued for this station.', 409)

    try:
        # Get next position
        result = db.execute(
            "SELECT COALESCE(MAX(position), 0) + 1 as next_pos FROM queue_entries WHERE station_id = ?",
            (station_id,)
        ).fetchone()
        position = result['next_pos']

        # Insert queue entry
        cursor = db.execute(
            """INSERT INTO queue_entries (guest_id, station_id, status, position)
               VALUES (?, ?, ?, ?)""",
            (guest_id, station_id, 'WAITING', position)
        )

        # Create or get interest_selections for this station's interest (if any)
        interest = db.execute(
            "SELECT id FROM interest_categories WHERE station_id = ?",
            (station_id,)
        ).fetchone()

        if interest:
            # Check if selection already exists
            existing_selection = db.execute(
                "SELECT id FROM interest_selections WHERE guest_id = ? AND interest_id = ?",
                (guest_id, interest['id'])
            ).fetchone()

            if not existing_selection:
                db.execute(
                    """INSERT INTO interest_selections (guest_id, interest_id, has_demo)
                       VALUES (?, ?, 1)""",
                    (guest_id, interest['id'])
                )

        db.commit()

        # Calculate estimated wait
        waiting_count = db.execute(
            "SELECT COUNT(*) as cnt FROM queue_entries WHERE station_id = ? AND status = 'WAITING'",
            (station_id,)
        ).fetchone()['cnt']
        estimated_wait = (waiting_count - 1) * station['estimated_demo_minutes']

        return jsonify({
            'queue_entry': {
                'entry_id': cursor.lastrowid,
                'station_name': station['name'],
                'position': position,
                'estimated_wait_minutes': estimated_wait
            }
        }), 201
    except Exception as e:
        db.rollback()
        return error_response('ERROR', str(e), 500)
