# seats_api.py
from flask import Blueprint, jsonify, request, render_template
from models import init_db, get_all_seats, get_seat_by_no, update_seat_booking, create_booking_record
from seat_logic import seat_safety_map_for_female, suggest_seats_for_female, build_seat_matrix
import json

bp = Blueprint('seats_api', __name__, template_folder='templates', static_folder='static')

@bp.before_app_first_request
def _setup_db():
    # ensure DB exists & seats created if needed
    init_db()

@bp.route('/seatmap')
def seatmap_page():
    """Renders a seatmap page (we will create a template)"""
    seats = get_all_seats()
    # send a seat matrix to template
    return render_template('seatmap.html', seats=seats)

@bp.route('/api/seats')
def api_seats():
    seats = get_all_seats()
    # return list of seats
    return jsonify([dict(s) for s in seats])

@bp.route('/api/seats/safety')
def api_safety():
    """Return safety metadata tailored for female passengers"""
    data = seat_safety_map_for_female()
    return jsonify(data)

@bp.route('/api/seats/suggestions')
def api_suggestions():
    gender = request.args.get('gender', 'Female')
    limit = int(request.args.get('limit', 5))
    if gender.lower() == 'female':
        s = suggest_seats_for_female(limit=limit)
        return jsonify(s)
    else:
        # For male or other, simply send free seats
        seats = get_all_seats()
        free = [s for s in seats if s['status'] == 'free']
        return jsonify(free[:limit])

@bp.route('/api/book', methods=['POST'])
def api_book():
    """
    Request JSON payload example:
    {
      "seat_no": "1A",
      "name": "Alice",
      "phone": "9999999999",
      "age": 28,
      "gender": "Female",
      "route": "CHENNAI → BANGLORE",
      "bus_type": "AC SLEEPER",
      "date": "2025-09-07"
    }
    """
    payload = request.get_json()
    if not payload:
        return jsonify({"ok": False, "error": "Invalid JSON"}), 400

    seat_no = payload.get('seat_no')
    name = payload.get('name')
    phone = payload.get('phone')
    age = payload.get('age')
    gender = payload.get('gender')
    route = payload.get('route')
    bus_type = payload.get('bus_type')
    date = payload.get('date')

    if not all([seat_no, name, phone, gender]):
        return jsonify({"ok": False, "error": "missing required fields"}), 400

    seat = get_seat_by_no(seat_no)
    if not seat:
        return jsonify({"ok": False, "error": "seat not found"}), 404

    if seat['status'] == 'booked':
        return jsonify({"ok": False, "error": "seat already booked"}), 409

    # attempt to lock/update
    success = update_seat_booking(seat_no, gender, name, phone)
    if not success:
        return jsonify({"ok": False, "error": "couldn't update seat - maybe race condition"}), 500

    # create bookings record
    create_booking_record(seat['id'], seat_no, name, phone, age, gender, route, bus_type, date)

    return jsonify({"ok": True, "seat_no": seat_no})
