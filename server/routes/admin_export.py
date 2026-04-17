"""Admin stats and export endpoints."""
import uuid
import csv
import io
from datetime import datetime
from flask import Blueprint, request, jsonify, Response
from server.db import get_db
from server.middleware.auth import require_admin_pin

export_bp = Blueprint('admin_export', __name__, url_prefix='/api/admin')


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


@export_bp.route('/stats', methods=['GET'])
@require_admin_pin
def get_stats():
    """Get summary statistics."""
    db = get_db()

    # Total registrations
    total_registrations = db.execute(
        "SELECT COUNT(*) as cnt FROM guests"
    ).fetchone()['cnt']

    # Total demos completed
    total_demos_completed = db.execute(
        "SELECT COUNT(*) as cnt FROM queue_entries WHERE status = 'COMPLETED'"
    ).fetchone()['cnt']

    # Registrations by interest
    registrations_by_interest = {}
    interest_stats = db.execute(
        """SELECT ic.label, COUNT(*) as cnt FROM interest_selections isel
           LEFT JOIN interest_categories ic ON isel.interest_id = ic.id
           GROUP BY ic.label"""
    ).fetchall()

    for row in interest_stats:
        label = row['label'] or 'Unknown'
        registrations_by_interest[label] = row['cnt']

    # Registrations by referral source
    registrations_by_referral = {}
    referral_stats = db.execute(
        """SELECT referral_source, COUNT(*) as cnt FROM guests
           GROUP BY referral_source"""
    ).fetchall()

    for row in referral_stats:
        source = row['referral_source'] or 'Not specified'
        registrations_by_referral[source] = row['cnt']

    # Queue depths
    queue_depths = {}
    queue_stats = db.execute(
        """SELECT ds.name, COUNT(*) as cnt FROM queue_entries qe
           JOIN demo_stations ds ON qe.station_id = ds.id
           WHERE qe.status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD')
           GROUP BY ds.name"""
    ).fetchall()

    for row in queue_stats:
        queue_depths[row['name']] = row['cnt']

    return jsonify({
        'total_registrations': total_registrations,
        'total_demos_completed': total_demos_completed,
        'registrations_by_interest': registrations_by_interest,
        'registrations_by_referral': registrations_by_referral,
        'queue_depths': queue_depths
    }), 200


@export_bp.route('/export', methods=['GET'])
@require_admin_pin
def export_csv():
    """Export guest data as CSV."""
    db = get_db()

    guests = db.execute(
        """SELECT id, first_name, last_name, email, phone, email_consent, referral_source,
                  is_existing_client, brought_friend, registered_at
           FROM guests ORDER BY registered_at DESC"""
    ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)

    # Write header
    writer.writerow([
        'first_name', 'last_name', 'email', 'phone', 'email_consent', 'referral_source',
        'is_existing_client', 'brought_friend', 'raffle_entries',
        'registered_at', 'interests', 'demos_completed', 'demos_not_completed'
    ])

    # Write rows
    for guest in guests:
        # Get interests
        interests = db.execute(
            """SELECT ic.label FROM interest_selections isel
               LEFT JOIN interest_categories ic ON isel.interest_id = ic.id
               WHERE isel.guest_id = ?""",
            (guest['id'],)
        ).fetchall()
        interests_str = ', '.join([row['label'] or 'Unknown' for row in interests])

        # Get demos completed
        demos_completed = db.execute(
            """SELECT ds.name FROM queue_entries qe
               JOIN demo_stations ds ON qe.station_id = ds.id
               WHERE qe.guest_id = ? AND qe.status = 'COMPLETED'""",
            (guest['id'],)
        ).fetchall()
        demos_completed_str = ', '.join([row['name'] for row in demos_completed])

        # Get demos not completed
        demos_not_completed = db.execute(
            """SELECT ds.name FROM queue_entries qe
               JOIN demo_stations ds ON qe.station_id = ds.id
               WHERE qe.guest_id = ? AND qe.status IN ('WAITING', 'CALLED', 'IN_DEMO', 'ON_HOLD', 'NO_SHOW')""",
            (guest['id'],)
        ).fetchall()
        demos_not_completed_str = ', '.join([row['name'] for row in demos_not_completed])

        raffle_entries = 3 if guest['brought_friend'] else 1

        writer.writerow([
            guest['first_name'],
            guest['last_name'],
            guest['email'],
            guest['phone'],
            '1' if guest['email_consent'] else '0',
            guest['referral_source'],
            '1' if guest['is_existing_client'] else '0',
            '1' if guest['brought_friend'] else '0',
            raffle_entries,
            guest['registered_at'],
            interests_str,
            demos_completed_str,
            demos_not_completed_str
        ])

    csv_data = output.getvalue()

    # Create response
    today = datetime.now().strftime('%Y-%m-%d')
    filename = f"openhouse_guests_{today}.csv"

    response = Response(csv_data, mimetype='text/csv')
    response.headers['Content-Disposition'] = f'attachment; filename={filename}'

    return response, 200
