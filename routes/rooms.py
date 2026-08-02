from flask import Blueprint, request, jsonify
from app import db
from models import ConferenceRoom, Booking
from datetime import datetime

rooms_bp = Blueprint('rooms', __name__)

@rooms_bp.route('/rooms', methods=['GET'])
def get_rooms():
    """List all conference rooms.

    Handles ``GET /rooms``. Takes no parameters.

    Returns:
        flask.Response: JSON envelope whose ``data`` is a list of room dicts
        (see :meth:`ConferenceRoom.to_dict`), ``error`` is ``None``, and
        ``status`` is 200.

    Examples:
        >>> client = create_app().test_client()
        >>> body = client.get('/rooms').get_json()
        >>> body['status']
        200

        >>> isinstance(body['data'], list)
        True
    """
    rooms = ConferenceRoom.query.all()
    return jsonify({'data': [r.to_dict() for r in rooms], 'error': None, 'status': 200})

@rooms_bp.route('/rooms/<int:room_id>', methods=['GET'])
def get_room(room_id):
    """Fetch a single conference room by ID.

    Handles ``GET /rooms/<room_id>``.

    Args:
        room_id (int): Primary key of the room, taken from the URL path.

    Returns:
        flask.Response: On success, a JSON envelope with ``data`` set to the
        room dict and ``status`` 200. If no room matches, a 404 envelope with
        ``data`` ``None`` and ``error`` ``'Room not found'`` (HTTP 404).

    Examples:
        >>> client = create_app().test_client()
        >>> client.get('/rooms/1').get_json()['data']['id']
        1

        >>> resp = client.get('/rooms/99999')
        >>> resp.status_code
        404
    """
    room = ConferenceRoom.query.get(room_id)
    if not room:
        return jsonify({'data': None, 'error': 'Room not found', 'status': 404}), 404
    return jsonify({'data': room.to_dict(), 'error': None, 'status': 200})

@rooms_bp.route('/rooms/<int:room_id>/availability', methods=['GET'])
def get_availability(room_id):
    """List a room's scheduled (booked) time slots, optionally filtered by date.

    Handles ``GET /rooms/<room_id>/availability``. Returns only bookings whose
    ``status == 'scheduled'`` — i.e. the slots that are actually taken;
    cancelled bookings are excluded. Note this returns *booked* slots, not free
    ones.

    Args:
        room_id (int): Primary key of the room, taken from the URL path.
        date (str, optional): Query-string parameter ``?date=YYYY-MM-DD``. When
            provided, results are restricted to bookings starting on that
            calendar date. An unparseable value yields a 400.

    Returns:
        flask.Response: On success, a JSON envelope with ``data`` set to a list
        of booking dicts (see :meth:`Booking.to_dict`) and ``status`` 200. If
        ``date`` is malformed, a 400 envelope with ``error`` ``'Invalid date
        format. Use YYYY-MM-DD.'`` (HTTP 400).

    Examples:
        All scheduled slots for room 1::

            >>> client = create_app().test_client()
            >>> client.get('/rooms/1/availability').get_json()['status']
            200

        Filtered to a single day, and the malformed-date error path::

            >>> client.get('/rooms/1/availability?date=2025-07-01').get_json()['status']
            200
            >>> client.get('/rooms/1/availability?date=07-2025').status_code
            400
    """
    date_str = request.args.get('date', type=str)
    query = Booking.query.filter(
        Booking.room_id == room_id,
        Booking.status == 'scheduled'
    )
    if date_str:
        try:
            target_date = datetime.fromisoformat(date_str).date()
            query = query.filter(db.func.date(Booking.start_time) == target_date)
        except ValueError:
            return jsonify({'data': None, 'error': 'Invalid date format. Use YYYY-MM-DD.', 'status': 400}), 400
    bookings = query.all()
    return jsonify({'data': [b.to_dict() for b in bookings], 'error': None, 'status': 200})
