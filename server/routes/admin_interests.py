"""Admin interest management endpoints."""
import uuid
from flask import Blueprint, request, jsonify
from server.db import get_db
from server.middleware.auth import require_admin_pin

interests_bp = Blueprint('admin_interests', __name__, url_prefix='/api/admin')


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


@interests_bp.route('/interests', methods=['GET'])
@require_admin_pin
def list_interests():
    """List all interest categories with station info."""
    db = get_db()

    interests = db.execute(
        """SELECT ic.id, ic.label, ic.description, ic.display_order, ic.station_id,
                  ds.id as s_id, ds.name as s_name
           FROM interest_categories ic
           LEFT JOIN demo_stations ds ON ic.station_id = ds.id
           ORDER BY ic.display_order ASC"""
    ).fetchall()

    result = []
    for interest in interests:
        station_info = None
        if interest['s_id']:
            station_info = {
                'id': interest['s_id'],
                'name': interest['s_name']
            }

        result.append({
            'id': interest['id'],
            'label': interest['label'],
            'description': interest['description'],
            'display_order': interest['display_order'],
            'station': station_info
        })

    return jsonify({'interests': result}), 200


@interests_bp.route('/interests', methods=['POST'])
@require_admin_pin
def create_interest():
    """Create a new interest category."""
    data = request.get_json() or {}
    db = get_db()

    errors = {}

    label = data.get('label', '').strip() if data.get('label') else ''
    description = data.get('description', '').strip() if data.get('description') else None
    display_order = data.get('display_order')
    station_id = data.get('station_id')

    # Validate label
    if not label:
        errors['label'] = 'Label is required.'
    elif len(label) > 100:
        errors['label'] = 'Label cannot exceed 100 characters.'
    else:
        # Check uniqueness
        existing = db.execute(
            "SELECT id FROM interest_categories WHERE label = ?",
            (label,)
        ).fetchone()
        if existing:
            return error_response('CONFLICT', 'Interest label already exists.', 409)

    # Validate description length
    if description and len(description) > 200:
        errors['description'] = 'Description cannot exceed 200 characters.'

    # Validate station_id if provided
    if station_id is not None:
        station = db.execute(
            "SELECT id FROM demo_stations WHERE id = ?",
            (station_id,)
        ).fetchone()
        if not station:
            errors['station_id'] = 'Referenced station does not exist.'

    if errors:
        return error_response('VALIDATION_ERROR', 'Validation failed.', 422, errors)

    # If display_order not provided, use MAX(display_order) + 1
    if display_order is None:
        result = db.execute(
            "SELECT COALESCE(MAX(display_order), 0) + 1 as next_order FROM interest_categories"
        ).fetchone()
        display_order = result['next_order']

    try:
        cursor = db.execute(
            """INSERT INTO interest_categories (label, description, display_order, station_id)
               VALUES (?, ?, ?, ?)""",
            (label, description, display_order, station_id)
        )
        db.commit()

        interest = db.execute(
            """SELECT ic.id, ic.label, ic.description, ic.display_order, ic.station_id,
                      ds.id as s_id, ds.name as s_name
               FROM interest_categories ic
               LEFT JOIN demo_stations ds ON ic.station_id = ds.id
               WHERE ic.id = ?""",
            (cursor.lastrowid,)
        ).fetchone()

        station_info = None
        if interest['s_id']:
            station_info = {
                'id': interest['s_id'],
                'name': interest['s_name']
            }

        return jsonify({
            'id': interest['id'],
            'label': interest['label'],
            'description': interest['description'],
            'display_order': interest['display_order'],
            'station': station_info
        }), 201
    except Exception as e:
        db.rollback()
        return error_response('ERROR', str(e), 500)


@interests_bp.route('/interests/<int:interest_id>', methods=['PUT'])
@require_admin_pin
def update_interest(interest_id):
    """Update an interest category (partial update)."""
    data = request.get_json() or {}
    db = get_db()

    interest = db.execute(
        "SELECT * FROM interest_categories WHERE id = ?",
        (interest_id,)
    ).fetchone()

    if not interest:
        return error_response('NOT_FOUND', 'Interest not found.', 404)

    errors = {}

    label = data.get('label')
    if label is not None:
        label = label.strip()
        if not label:
            errors['label'] = 'Label cannot be empty.'
        elif len(label) > 100:
            errors['label'] = 'Label cannot exceed 100 characters.'
        elif label != interest['label']:
            existing = db.execute(
                "SELECT id FROM interest_categories WHERE label = ? AND id != ?",
                (label, interest_id)
            ).fetchone()
            if existing:
                return error_response('CONFLICT', 'Interest label already exists.', 409)

    description = data.get('description')
    if description is not None:
        description = description.strip()
        if description and len(description) > 200:
            errors['description'] = 'Description cannot exceed 200 characters.'

    display_order = data.get('display_order')
    station_id = data.get('station_id', interest['station_id'])  # Allow explicit null

    if station_id is not None:
        station = db.execute(
            "SELECT id FROM demo_stations WHERE id = ?",
            (station_id,)
        ).fetchone()
        if not station:
            errors['station_id'] = 'Referenced station does not exist.'

    if errors:
        return error_response('VALIDATION_ERROR', 'Validation failed.', 422, errors)

    # Build update values
    update_label = label if label is not None else interest['label']
    update_desc = description if description is not None else interest['description']
    update_order = display_order if display_order is not None else interest['display_order']
    update_station_id = station_id if 'station_id' in data else interest['station_id']

    try:
        db.execute(
            """UPDATE interest_categories SET label = ?, description = ?, display_order = ?, station_id = ?
               WHERE id = ?""",
            (update_label, update_desc, update_order, update_station_id, interest_id)
        )
        db.commit()

        updated = db.execute(
            """SELECT ic.id, ic.label, ic.description, ic.display_order, ic.station_id,
                      ds.id as s_id, ds.name as s_name
               FROM interest_categories ic
               LEFT JOIN demo_stations ds ON ic.station_id = ds.id
               WHERE ic.id = ?""",
            (interest_id,)
        ).fetchone()

        station_info = None
        if updated['s_id']:
            station_info = {
                'id': updated['s_id'],
                'name': updated['s_name']
            }

        return jsonify({
            'id': updated['id'],
            'label': updated['label'],
            'description': updated['description'],
            'display_order': updated['display_order'],
            'station': station_info
        }), 200
    except Exception as e:
        db.rollback()
        return error_response('ERROR', str(e), 500)


@interests_bp.route('/interests/<int:interest_id>', methods=['DELETE'])
@require_admin_pin
def delete_interest(interest_id):
    """Delete an interest category (retain orphaned selections)."""
    db = get_db()

    interest = db.execute(
        "SELECT * FROM interest_categories WHERE id = ?",
        (interest_id,)
    ).fetchone()

    if not interest:
        return error_response('NOT_FOUND', 'Interest not found.', 404)

    # Check if there are selections for this interest
    selection_count = db.execute(
        "SELECT COUNT(*) as cnt FROM interest_selections WHERE interest_id = ?",
        (interest_id,)
    ).fetchone()['cnt']

    try:
        # Temporarily disable FK constraints to allow orphaned selections
        db.execute('PRAGMA foreign_keys=OFF')
        db.execute(
            "DELETE FROM interest_categories WHERE id = ?",
            (interest_id,)
        )
        db.execute('PRAGMA foreign_keys=ON')
        db.commit()

        response = {'deleted': True}
        if selection_count > 0:
            response['warning'] = f"{selection_count} guest selections for this interest were retained for export purposes."

        return jsonify(response), 200
    except Exception as e:
        db.rollback()
        db.execute('PRAGMA foreign_keys=ON')  # Re-enable FKs on error
        return error_response('ERROR', str(e), 500)
