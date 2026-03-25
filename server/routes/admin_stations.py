"""Admin station management endpoints."""
import uuid
from flask import Blueprint, request, jsonify
from server.db import get_db
from server.middleware.auth import require_admin_pin

stations_bp = Blueprint('admin_stations', __name__, url_prefix='/api/admin')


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


@stations_bp.route('/stations', methods=['GET'])
@require_admin_pin
def list_stations():
    """List all demo stations with queue info."""
    db = get_db()

    stations = db.execute(
        "SELECT * FROM demo_stations ORDER BY display_order ASC"
    ).fetchall()

    result = []
    for station in stations:
        # Count active queue entries
        queue_depth = db.execute(
            """SELECT COUNT(*) as cnt FROM queue_entries
               WHERE station_id = ? AND status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')""",
            (station['id'],)
        ).fetchone()['cnt']

        # Get current demo (IN_DEMO entry)
        current_demo = db.execute(
            """SELECT qe.id, qe.called_at, g.first_name, g.last_name
               FROM queue_entries qe
               JOIN guests g ON qe.guest_id = g.id
               WHERE qe.station_id = ? AND qe.status = 'IN_DEMO'
               LIMIT 1""",
            (station['id'],)
        ).fetchone()

        result.append({
            'id': station['id'],
            'name': station['name'],
            'description': station['description'],
            'is_active': bool(station['is_active']),
            'estimated_demo_minutes': station['estimated_demo_minutes'],
            'display_order': station['display_order'],
            'queue_depth': queue_depth,
            'current_demo': {
                'guest_name': f"{current_demo['first_name']} {current_demo['last_name']}",
                'entry_id': current_demo['id'],
                'started_at': current_demo['called_at']
            } if current_demo else None
        })

    return jsonify({'stations': result}), 200


@stations_bp.route('/stations', methods=['POST'])
@require_admin_pin
def create_station():
    """Create a new demo station."""
    data = request.get_json() or {}
    db = get_db()

    errors = {}

    name = data.get('name', '').strip() if data.get('name') else ''
    description = data.get('description', '').strip() if data.get('description') else None
    estimated_demo_minutes = data.get('estimated_demo_minutes')
    is_active = data.get('is_active', True)
    display_order = data.get('display_order')

    # Validate name
    if not name:
        errors['name'] = 'Name is required.'
    elif len(name) > 100:
        errors['name'] = 'Name cannot exceed 100 characters.'
    else:
        # Check uniqueness
        existing = db.execute(
            "SELECT id FROM demo_stations WHERE name = ?",
            (name,)
        ).fetchone()
        if existing:
            return error_response('CONFLICT', 'Station name already exists.', 409)

    # Validate estimated_demo_minutes
    if estimated_demo_minutes is None:
        errors['estimated_demo_minutes'] = 'estimated_demo_minutes is required.'
    elif not isinstance(estimated_demo_minutes, int) or estimated_demo_minutes < 5 or estimated_demo_minutes > 60:
        errors['estimated_demo_minutes'] = 'estimated_demo_minutes must be an integer between 5 and 60.'

    if errors:
        return error_response('VALIDATION_ERROR', 'Validation failed.', 422, errors)

    # If display_order not provided, use MAX(display_order) + 1
    if display_order is None:
        result = db.execute(
            "SELECT COALESCE(MAX(display_order), 0) + 1 as next_order FROM demo_stations"
        ).fetchone()
        display_order = result['next_order']

    try:
        cursor = db.execute(
            """INSERT INTO demo_stations (name, description, estimated_demo_minutes, is_active, display_order)
               VALUES (?, ?, ?, ?, ?)""",
            (name, description, estimated_demo_minutes, 1 if is_active else 0, display_order)
        )
        db.commit()

        station = db.execute(
            "SELECT * FROM demo_stations WHERE id = ?",
            (cursor.lastrowid,)
        ).fetchone()

        return jsonify({
            'id': station['id'],
            'name': station['name'],
            'description': station['description'],
            'is_active': bool(station['is_active']),
            'estimated_demo_minutes': station['estimated_demo_minutes'],
            'display_order': station['display_order'],
            'queue_depth': 0,
            'current_demo': None
        }), 201
    except Exception as e:
        db.rollback()
        return error_response('ERROR', str(e), 500)


@stations_bp.route('/stations/<int:station_id>', methods=['PUT'])
@require_admin_pin
def update_station(station_id):
    """Update a demo station (partial update)."""
    data = request.get_json() or {}
    db = get_db()

    station = db.execute(
        "SELECT * FROM demo_stations WHERE id = ?",
        (station_id,)
    ).fetchone()

    if not station:
        return error_response('NOT_FOUND', 'Station not found.', 404)

    errors = {}

    # Validate fields if provided
    name = data.get('name')
    if name is not None:
        name = name.strip()
        if not name:
            errors['name'] = 'Name cannot be empty.'
        elif len(name) > 100:
            errors['name'] = 'Name cannot exceed 100 characters.'
        elif name != station['name']:
            # Check uniqueness if changed
            existing = db.execute(
                "SELECT id FROM demo_stations WHERE name = ? AND id != ?",
                (name, station_id)
            ).fetchone()
            if existing:
                return error_response('CONFLICT', 'Station name already exists.', 409)

    estimated_demo_minutes = data.get('estimated_demo_minutes')
    if estimated_demo_minutes is not None:
        if not isinstance(estimated_demo_minutes, int) or estimated_demo_minutes < 5 or estimated_demo_minutes > 60:
            errors['estimated_demo_minutes'] = 'estimated_demo_minutes must be an integer between 5 and 60.'

    is_active = data.get('is_active')
    display_order = data.get('display_order')

    if errors:
        return error_response('VALIDATION_ERROR', 'Validation failed.', 422, errors)

    # Build update values
    update_name = name if name is not None else station['name']
    update_minutes = estimated_demo_minutes if estimated_demo_minutes is not None else station['estimated_demo_minutes']
    update_active = is_active if is_active is not None else station['is_active']
    update_order = display_order if display_order is not None else station['display_order']

    try:
        db.execute(
            """UPDATE demo_stations SET name = ?, estimated_demo_minutes = ?, is_active = ?, display_order = ?
               WHERE id = ?""",
            (update_name, update_minutes, 1 if update_active else 0, update_order, station_id)
        )
        db.commit()

        updated = db.execute(
            "SELECT * FROM demo_stations WHERE id = ?",
            (station_id,)
        ).fetchone()

        # Get queue depth and current demo
        queue_depth = db.execute(
            """SELECT COUNT(*) as cnt FROM queue_entries
               WHERE station_id = ? AND status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')""",
            (station_id,)
        ).fetchone()['cnt']

        current_demo = db.execute(
            """SELECT qe.id, qe.called_at, g.first_name, g.last_name
               FROM queue_entries qe
               JOIN guests g ON qe.guest_id = g.id
               WHERE qe.station_id = ? AND qe.status = 'IN_DEMO'
               LIMIT 1""",
            (station_id,)
        ).fetchone()

        return jsonify({
            'id': updated['id'],
            'name': updated['name'],
            'description': updated['description'],
            'is_active': bool(updated['is_active']),
            'estimated_demo_minutes': updated['estimated_demo_minutes'],
            'display_order': updated['display_order'],
            'queue_depth': queue_depth,
            'current_demo': {
                'guest_name': f"{current_demo['first_name']} {current_demo['last_name']}",
                'entry_id': current_demo['id'],
                'started_at': current_demo['called_at']
            } if current_demo else None
        }), 200
    except Exception as e:
        db.rollback()
        return error_response('ERROR', str(e), 500)


@stations_bp.route('/stations/<int:station_id>', methods=['DELETE'])
@require_admin_pin
def delete_station(station_id):
    """Delete a demo station (only if no active queue entries)."""
    db = get_db()

    station = db.execute(
        "SELECT * FROM demo_stations WHERE id = ?",
        (station_id,)
    ).fetchone()

    if not station:
        return error_response('NOT_FOUND', 'Station not found.', 404)

    # Check for active queue entries
    active_count = db.execute(
        """SELECT COUNT(*) as cnt FROM queue_entries
           WHERE station_id = ? AND status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')""",
        (station_id,)
    ).fetchone()['cnt']

    if active_count > 0:
        return error_response('CONFLICT',
            'Cannot delete station with active queue entries. Complete or remove all entries first.',
            409)

    try:
        # Unlink any interest_categories
        db.execute(
            "UPDATE interest_categories SET station_id = NULL WHERE station_id = ?",
            (station_id,)
        )
        # Delete station
        db.execute(
            "DELETE FROM demo_stations WHERE id = ?",
            (station_id,)
        )
        db.commit()

        return jsonify({'deleted': True}), 200
    except Exception as e:
        db.rollback()
        return error_response('ERROR', str(e), 500)
