"""Public registration and queue status routes."""
import re
import uuid
from flask import Blueprint, request, jsonify
from server.db import get_db

registration_bp = Blueprint('registration', __name__, url_prefix='/api')

REFERRAL_SOURCES = [
    "Friend/Family",
    "Social Media",
    "Google",
    "Drove By",
    "Other"
]

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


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


def validate_name(name, field_name):
    """Validate first_name or last_name."""
    if not name:
        return f"{field_name} is required."
    name = name.strip()
    if not name:
        return f"{field_name} cannot be empty."
    if len(name) > 50:
        return f"{field_name} cannot exceed 50 characters."
    return None


def validate_email(email):
    """Validate email format and length."""
    if not email:
        return "Email is required."
    if len(email) < 5 or len(email) > 254:
        return "Email must be 5-254 characters."
    if not re.match(EMAIL_PATTERN, email):
        return "Invalid email format."
    return None


def validate_phone(phone):
    """Validate phone number (optional, but if provided must be 10-15 digits)."""
    if not phone:
        return None
    # Strip non-digit characters
    digits_only = re.sub(r'\D', '', phone)
    if len(digits_only) < 10 or len(digits_only) > 15:
        return "Phone must be 10-15 digits."
    return None


def validate_email_consent(email_consent):
    """Email consent must be explicitly True."""
    if email_consent is not True:
        return "Email consent is required to register."
    return None


def validate_required_bool(value, field_name):
    """Field must be explicitly True or False."""
    if value is True or value is False:
        return None
    return f"{field_name} is required and must be true or false."


def validate_referral_source(referral_source):
    """Validate referral source if provided."""
    if not referral_source:
        return None
    if referral_source not in REFERRAL_SOURCES:
        return f"Invalid referral source. Must be one of: {', '.join(REFERRAL_SOURCES)}"
    return None


def validate_interest_ids(interest_ids, db):
    """Validate interest IDs exist in database."""
    if not interest_ids:
        return None, None

    if not isinstance(interest_ids, list):
        return "interest_ids must be an array.", None

    errors = []
    for interest_id in interest_ids:
        if not isinstance(interest_id, int):
            errors.append(f"Invalid interest ID: {interest_id}")
            continue
        result = db.execute(
            "SELECT id FROM interest_categories WHERE id = ?",
            (interest_id,)
        ).fetchone()
        if not result:
            errors.append(f"Interest ID {interest_id} does not exist.")

    if errors:
        return " ".join(errors), None

    return None, interest_ids


def register_guest(data, db):
    """Register a new guest with interests and queue entries. Returns (result_dict, error_msg, status_code)."""
    errors = {}

    # Get and validate fields
    first_name = data.get('first_name', '').strip() if data.get('first_name') else ''
    last_name = data.get('last_name', '').strip() if data.get('last_name') else ''
    email = data.get('email', '').strip().lower() if data.get('email') else ''
    phone = data.get('phone', '').strip() if data.get('phone') else None
    email_consent = data.get('email_consent')
    referral_source = data.get('referral_source')
    is_existing_client = data.get('is_existing_client')
    brought_friend = data.get('brought_friend')
    interest_ids = data.get('interest_ids', [])

    # Validate first_name
    err = validate_name(first_name, 'first_name')
    if err:
        errors['first_name'] = err

    # Validate last_name
    err = validate_name(last_name, 'last_name')
    if err:
        errors['last_name'] = err

    # Validate email
    err = validate_email(email)
    if err:
        errors['email'] = err

    # Validate phone
    if phone:
        err = validate_phone(phone)
        if err:
            errors['phone'] = err

    # Validate email_consent
    err = validate_email_consent(email_consent)
    if err:
        errors['email_consent'] = err

    # Validate is_existing_client (required boolean)
    err = validate_required_bool(is_existing_client, 'is_existing_client')
    if err:
        errors['is_existing_client'] = err

    # Validate brought_friend (required boolean)
    err = validate_required_bool(brought_friend, 'brought_friend')
    if err:
        errors['brought_friend'] = err

    # If existing client, referral_source is stored as NULL regardless of input
    if is_existing_client is True:
        referral_source = None

    # Validate referral_source only when not an existing client
    if referral_source:
        err = validate_referral_source(referral_source)
        if err:
            errors['referral_source'] = err

    # Validate interest_ids
    if interest_ids:
        err, valid_ids = validate_interest_ids(interest_ids, db)
        if err:
            errors['interest_ids'] = err
    else:
        valid_ids = []

    if errors:
        return None, ('VALIDATION_ERROR', errors, 422)

    # Check for duplicate email
    existing = db.execute(
        "SELECT id FROM guests WHERE LOWER(email) = LOWER(?)",
        (email,)
    ).fetchone()
    if existing:
        return None, ('DUPLICATE_EMAIL', None, 409)

    # Start transaction - insert guest
    try:
        # Strip non-digits from phone for storage
        phone_clean = None
        if phone:
            phone_clean = re.sub(r'\D', '', phone)

        cursor = db.execute(
            """INSERT INTO guests (first_name, last_name, email, phone, email_consent, referral_source,
                                   is_existing_client, brought_friend)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (first_name, last_name, email, phone_clean, 1 if email_consent else 0, referral_source,
             1 if is_existing_client else 0, 1 if brought_friend else 0)
        )
        guest_id = cursor.lastrowid

        queue_entries = []
        interests = []

        # Process interests
        for interest_id in valid_ids:
            interest = db.execute(
                "SELECT id, label, station_id FROM interest_categories WHERE id = ?",
                (interest_id,)
            ).fetchone()

            interests.append(interest['label'])

            # Insert interest_selection with has_demo = 0 initially
            db.execute(
                """INSERT INTO interest_selections (guest_id, interest_id, has_demo)
                   VALUES (?, ?, ?)""",
                (guest_id, interest_id, 0)
            )

            # Check if interest has a demo station
            if interest['station_id']:
                station = db.execute(
                    "SELECT id, name, estimated_demo_minutes, is_active FROM demo_stations WHERE id = ?",
                    (interest['station_id'],)
                ).fetchone()

                if station and station['is_active']:
                    # Update has_demo to True
                    db.execute(
                        "UPDATE interest_selections SET has_demo = 1 WHERE guest_id = ? AND interest_id = ?",
                        (guest_id, interest_id)
                    )

                    # Get next position for this station
                    result = db.execute(
                        "SELECT COALESCE(MAX(position), 0) + 1 as next_pos FROM queue_entries WHERE station_id = ?",
                        (station['id'],)
                    ).fetchone()
                    position = result['next_pos']

                    # Insert queue entry
                    db.execute(
                        """INSERT INTO queue_entries (guest_id, station_id, status, position)
                           VALUES (?, ?, ?, ?)""",
                        (guest_id, station['id'], 'WAITING', position)
                    )

                    # Calculate position_in_queue: how many WAITING entries at this station
                    # have a lower position than this guest's entry
                    ahead_count = db.execute(
                        "SELECT COUNT(*) as cnt FROM queue_entries WHERE station_id = ? AND status = 'WAITING' AND position < ?",
                        (station['id'], position)
                    ).fetchone()['cnt']
                    position_in_queue = ahead_count + 1

                    estimated_wait = (position_in_queue - 1) * station['estimated_demo_minutes']

                    queue_entries.append({
                        'station_name': station['name'],
                        'position_in_queue': position_in_queue,
                        'estimated_wait_minutes': estimated_wait
                    })

        db.commit()

        # Get guest data
        guest = db.execute(
            "SELECT id, first_name, last_name, registered_at FROM guests WHERE id = ?",
            (guest_id,)
        ).fetchone()

        return {
            'guest': {
                'id': guest['id'],
                'first_name': guest['first_name'],
                'last_name': guest['last_name'],
                'registered_at': guest['registered_at']
            },
            'queue_entries': queue_entries,
            'interests': interests,
            'raffle_entered': True
        }, (None, None, 201)

    except Exception as e:
        db.rollback()
        return None, ('ERROR', str(e), 500)


@registration_bp.route('/register', methods=['POST'])
def register():
    """Register a new guest."""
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


@registration_bp.route('/interests', methods=['GET'])
def get_interests():
    """Get all interest categories with demo station info."""
    db = get_db()

    interests = db.execute(
        """SELECT ic.id, ic.label, ic.description, ic.display_order, ic.station_id,
                  ds.is_active
           FROM interest_categories ic
           LEFT JOIN demo_stations ds ON ic.station_id = ds.id
           ORDER BY ic.display_order ASC"""
    ).fetchall()

    result = []
    for interest in interests:
        has_demo = interest['station_id'] is not None and bool(interest['is_active'])
        result.append({
            'id': interest['id'],
            'label': interest['label'],
            'description': interest['description'],
            'has_demo': has_demo,
            'demo_station_id': interest['station_id'] if has_demo else None,
            'display_order': interest['display_order']
        })

    return jsonify({'interests': result}), 200


@registration_bp.route('/queue/status/<int:guest_id>', methods=['GET'])
def get_queue_status(guest_id):
    """Get guest's queue status."""
    db = get_db()

    guest = db.execute(
        "SELECT first_name, last_name FROM guests WHERE id = ?",
        (guest_id,)
    ).fetchone()

    if not guest:
        return error_response('NOT_FOUND', 'Guest not found', 404)

    queue_entries = db.execute(
        """SELECT qe.id, qe.status, qe.position, qe.created_at,
                  ds.id as station_id, ds.name as station_name, ds.estimated_demo_minutes
           FROM queue_entries qe
           JOIN demo_stations ds ON qe.station_id = ds.id
           WHERE qe.guest_id = ?
           ORDER BY ds.name ASC""",
        (guest_id,)
    ).fetchall()

    entries = []
    for entry in queue_entries:
        # Count WAITING entries with lower position at this station
        waiting_count = db.execute(
            """SELECT COUNT(*) as cnt FROM queue_entries
               WHERE station_id = ?
               AND status = 'WAITING' AND position < ?""",
            (entry['station_id'], entry['position'])
        ).fetchone()['cnt']

        position_in_queue = waiting_count + 1  # Add 1 for the guest's own position

        # Calculate estimated wait
        if entry['status'] == 'ON_HOLD':
            estimated_wait = None
        else:
            estimated_wait = (position_in_queue - 1) * entry['estimated_demo_minutes']

        entries.append({
            'station_name': entry['station_name'],
            'status': entry['status'],
            'position_in_queue': position_in_queue,
            'estimated_wait_minutes': estimated_wait
        })

    return jsonify({
        'guest_name': f"{guest['first_name']} {guest['last_name']}",
        'queue_entries': entries
    }), 200

