"""Admin queue management endpoints."""
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify
from server.db import get_db
from server.middleware.auth import require_admin_pin

queue_bp = Blueprint('admin_queue', __name__, url_prefix='/api/admin')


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


@queue_bp.route('/queue/<int:station_id>', methods=['GET'])
@require_admin_pin
def get_queue(station_id):
    """Get queue state for a station."""
    db = get_db()

    station = db.execute(
        "SELECT * FROM demo_stations WHERE id = ?",
        (station_id,)
    ).fetchone()

    if not station:
        return error_response('NOT_FOUND', 'Station not found.', 404)

    # Get current demo
    current_demo = db.execute(
        """SELECT qe.id, qe.called_at, g.first_name, g.last_name
           FROM queue_entries qe
           JOIN guests g ON qe.guest_id = g.id
           WHERE qe.station_id = ? AND qe.status = 'IN_DEMO'
           LIMIT 1""",
        (station_id,)
    ).fetchone()

    current_demo_info = None
    if current_demo:
        # Calculate elapsed minutes
        elapsed_minutes = int((datetime.utcnow() - datetime.fromisoformat(current_demo['called_at'].replace('Z', '').replace('+00:00', ''))).total_seconds() / 60)
        current_demo_info = {
            'entry_id': current_demo['id'],
            'guest_name': f"{current_demo['first_name']} {current_demo['last_name']}",
            'started_at': current_demo['called_at'],
            'elapsed_minutes': elapsed_minutes
        }

    # Get called entry
    called = db.execute(
        """SELECT qe.id, qe.called_at, g.first_name, g.last_name
           FROM queue_entries qe
           JOIN guests g ON qe.guest_id = g.id
           WHERE qe.station_id = ? AND qe.status = 'CALLED'
           LIMIT 1""",
        (station_id,)
    ).fetchone()

    called_info = None
    if called:
        called_info = {
            'entry_id': called['id'],
            'guest_name': f"{called['first_name']} {called['last_name']}",
            'called_at': called['called_at']
        }

    # Get queue entries (WAITING and ON_HOLD)
    queue_entries = db.execute(
        """SELECT qe.id, qe.guest_id, qe.status, qe.position, qe.created_at,
                  g.first_name, g.last_name
           FROM queue_entries qe
           JOIN guests g ON qe.guest_id = g.id
           WHERE qe.station_id = ? AND qe.status IN ('WAITING', 'ON_HOLD')
           ORDER BY qe.position ASC""",
        (station_id,)
    ).fetchall()

    queue = []
    for entry in queue_entries:
        # Calculate waited_minutes
        created = datetime.fromisoformat(entry['created_at'].replace('Z', '').replace('+00:00', ''))
        waited_minutes = int((datetime.utcnow() - created).total_seconds() / 60)

        queue_item = {
            'entry_id': entry['id'],
            'guest_name': f"{entry['first_name']} {entry['last_name']}",
            'status': entry['status'],
            'position': entry['position'],
            'waited_minutes': waited_minutes
        }

        # Add reason for ON_HOLD entries
        if entry['status'] == 'ON_HOLD':
            in_demo_station = db.execute(
                """SELECT ds.name FROM queue_entries qe
                   JOIN demo_stations ds ON qe.station_id = ds.id
                   WHERE qe.guest_id = ? AND qe.status = 'IN_DEMO'
                   LIMIT 1""",
                (entry['guest_id'],)
            ).fetchone()

            if in_demo_station:
                queue_item['reason'] = f"Currently in demo at {in_demo_station['name']}"

        queue.append(queue_item)

    return jsonify({
        'station': {
            'id': station['id'],
            'name': station['name'],
            'estimated_demo_minutes': station['estimated_demo_minutes']
        },
        'current_demo': current_demo_info,
        'called': called_info,
        'queue': queue
    }), 200


def advance_queue_impl(station_id, db):
    """Execute the queue advancement algorithm. Returns (response_dict, error_info)."""
    station = db.execute(
        "SELECT * FROM demo_stations WHERE id = ?",
        (station_id,)
    ).fetchone()

    if not station:
        return None, ('NOT_FOUND', 'Station not found.', 404)

    # Step 1: Check for CALLED guest
    called_guest = db.execute(
        """SELECT qe.id, g.first_name, g.last_name FROM queue_entries qe
           JOIN guests g ON qe.guest_id = g.id
           WHERE qe.station_id = ? AND qe.status = 'CALLED'""",
        (station_id,)
    ).fetchone()

    if called_guest:
        msg = f"{called_guest['first_name']} {called_guest['last_name']} has been called but hasn't started their demo yet. Start their demo or mark as No Show first."
        return None, ('GUEST_ALREADY_CALLED', msg, 409)

    # Step 2: AUTO-COMPLETE IN_DEMO guest
    completed_info = None
    in_demo = db.execute(
        """SELECT qe.id, qe.guest_id, g.first_name, g.last_name FROM queue_entries qe
           JOIN guests g ON qe.guest_id = g.id
           WHERE qe.station_id = ? AND qe.status = 'IN_DEMO'""",
        (station_id,)
    ).fetchone()

    cascade_released = []
    if in_demo:
        guest_id = in_demo['guest_id']

        # Mark as COMPLETED
        db.execute(
            "UPDATE queue_entries SET status = 'COMPLETED', completed_at = datetime('now') WHERE id = ?",
            (in_demo['id'],)
        )

        completed_info = {
            'entry_id': in_demo['id'],
            'guest_name': f"{in_demo['first_name']} {in_demo['last_name']}",
            'cascade_released': []
        }

        # Check if guest has other IN_DEMO entries
        other_in_demo = db.execute(
            """SELECT COUNT(*) as cnt FROM queue_entries
               WHERE guest_id = ? AND status = 'IN_DEMO' AND id != ?""",
            (guest_id, in_demo['id'])
        ).fetchone()['cnt']

        if other_in_demo == 0:
            # Release all ON_HOLD entries for this guest
            on_hold_entries = db.execute(
                """SELECT qe.id, qe.station_id, ds.name FROM queue_entries qe
                   JOIN demo_stations ds ON qe.station_id = ds.id
                   WHERE qe.guest_id = ? AND qe.status = 'ON_HOLD'""",
                (guest_id,)
            ).fetchall()

            for entry in on_hold_entries:
                db.execute(
                    "UPDATE queue_entries SET status = 'WAITING' WHERE id = ?",
                    (entry['id'],)
                )
                cascade_released.append({
                    'station_name': entry['name'],
                    'status': 'WAITING'
                })

        if cascade_released:
            completed_info['cascade_released'] = cascade_released

    # Step 3: CALL NEXT
    called_info = None
    next_waiting = db.execute(
        """SELECT qe.id, qe.position, g.first_name, g.last_name FROM queue_entries qe
           JOIN guests g ON qe.guest_id = g.id
           WHERE qe.station_id = ? AND qe.status = 'WAITING'
           ORDER BY qe.position ASC LIMIT 1""",
        (station_id,)
    ).fetchone()

    if next_waiting:
        db.execute(
            "UPDATE queue_entries SET status = 'CALLED', called_at = datetime('now') WHERE id = ?",
            (next_waiting['id'],)
        )

        called_info = {
            'entry_id': next_waiting['id'],
            'guest_name': f"{next_waiting['first_name']} {next_waiting['last_name']}",
            'position': next_waiting['position']
        }

    # Step 4: COMMIT
    db.commit()

    # Step 5: RETURN
    if not completed_info and not called_info:
        response = {
            'completed': None,
            'called': None,
            'message': 'Queue is empty.'
        }
    else:
        response = {
            'completed': completed_info,
            'called': called_info
        }

    return response, (None, None, 200)


@queue_bp.route('/queue/<int:station_id>/next', methods=['POST'])
@require_admin_pin
def advance_queue(station_id):
    """Advance queue: complete current demo and call next guest."""
    db = get_db()

    result, error_info = advance_queue_impl(station_id, db)

    if error_info[0]:
        code, msg, status = error_info
        return error_response(code, msg, status)

    return jsonify(result), 200


@queue_bp.route('/queue/entry/<int:entry_id>/status', methods=['POST'])
@require_admin_pin
def update_entry_status(entry_id):
    """Manual status transition for queue entry."""
    data = request.get_json() or {}
    db = get_db()

    entry = db.execute(
        """SELECT qe.id, qe.guest_id, qe.status, qe.station_id, g.first_name, g.last_name
           FROM queue_entries qe
           JOIN guests g ON qe.guest_id = g.id
           WHERE qe.id = ?""",
        (entry_id,)
    ).fetchone()

    if not entry:
        return error_response('NOT_FOUND', 'Queue entry not found.', 404)

    new_status = data.get('new_status')
    current_status = entry['status']

    # Validate transition
    allowed_transitions = {
        'CALLED': ['IN_DEMO', 'NO_SHOW'],
        'WAITING': ['NO_SHOW']
    }

    if current_status not in allowed_transitions or new_status not in allowed_transitions.get(current_status, []):
        msg = f"Invalid transition from {current_status} to {new_status}."
        return error_response('INVALID_TRANSITION', msg, 422)

    try:
        cascade_effects = []

        if new_status == 'IN_DEMO':
            # CALLED → IN_DEMO: Hold other WAITING entries for this guest
            db.execute(
                "UPDATE queue_entries SET status = 'IN_DEMO', called_at = datetime('now') WHERE id = ?",
                (entry_id,)
            )

            # Hold all other WAITING entries for this guest
            other_waiting = db.execute(
                """SELECT qe.id, qe.station_id, ds.name FROM queue_entries qe
                   JOIN demo_stations ds ON qe.station_id = ds.id
                   WHERE qe.guest_id = ? AND qe.id != ? AND qe.status = 'WAITING'""",
                (entry['guest_id'], entry_id)
            ).fetchall()

            for other_entry in other_waiting:
                db.execute(
                    "UPDATE queue_entries SET status = 'ON_HOLD' WHERE id = ?",
                    (other_entry['id'],)
                )
                cascade_effects.append({
                    'entry_id': other_entry['id'],
                    'station_name': other_entry['name'],
                    'new_status': 'ON_HOLD'
                })

        else:  # NO_SHOW
            db.execute(
                "UPDATE queue_entries SET status = 'NO_SHOW' WHERE id = ?",
                (entry_id,)
            )

        db.commit()

        return jsonify({
            'entry': {
                'entry_id': entry_id,
                'status': new_status,
                'guest_name': f"{entry['first_name']} {entry['last_name']}"
            },
            'cascade_effects': cascade_effects
        }), 200
    except Exception as e:
        db.rollback()
        return error_response('ERROR', str(e), 500)
