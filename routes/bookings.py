from flask import Blueprint, request, jsonify
from app import db
from models import Booking, ConferenceRoom, Employee
from utils.conflict import check_overlap
from datetime import datetime

bookings_bp = Blueprint('bookings', __name__)

@bookings_bp.route('/bookings', methods=['GET'])
def get_bookings():
    """List bookings, optionally filtered by room and/or organizer.

    Handles ``GET /bookings``. Filters are combined with AND. Bookings of every
    status are returned (including cancelled) — this endpoint does not filter on
    ``status``.

    Args:
        room_id (int, optional): Query-string parameter ``?room_id=`` to
            restrict results to one room.
        organizer_id (int, optional): Query-string parameter ``?organizer_id=``
            to restrict results to one organizer.

    Returns:
        flask.Response: JSON envelope with ``data`` set to a list of booking
        dicts (see :meth:`Booking.to_dict`) and ``status`` 200.

    Examples:
        >>> client = create_app().test_client()
        >>> client.get('/bookings').get_json()['status']
        200

        >>> body = client.get('/bookings?room_id=1&organizer_id=1').get_json()
        >>> all(b['room_id'] == 1 for b in body['data'])
        True
    """
    room_id = request.args.get('room_id', type=int)
    organizer_id = request.args.get('organizer_id', type=int)
    query = Booking.query
    if room_id:
        query = query.filter_by(room_id=room_id)
    if organizer_id:
        query = query.filter_by(organizer_id=organizer_id)
    bookings = query.all()
    return jsonify({'data': [b.to_dict() for b in bookings], 'error': None, 'status': 200})

@bookings_bp.route('/bookings/<int:booking_id>', methods=['GET'])
def get_booking(booking_id):
    """Fetch a single booking by ID.

    Handles ``GET /bookings/<booking_id>``.

    Args:
        booking_id (int): Primary key of the booking, taken from the URL path.

    Returns:
        flask.Response: On success, a JSON envelope with ``data`` set to the
        booking dict and ``status`` 200. If no booking matches, a 404 envelope
        with ``error`` ``'Booking not found'`` (HTTP 404).

    Examples:
        >>> client = create_app().test_client()
        >>> client.get('/bookings/1').get_json()['data']['id']
        1

        >>> client.get('/bookings/99999').status_code
        404
    """
    booking = Booking.query.get(booking_id)
    if not booking:
        return jsonify({'data': None, 'error': 'Booking not found', 'status': 404}), 404
    return jsonify({'data': booking.to_dict(), 'error': None, 'status': 200})

@bookings_bp.route('/bookings', methods=['POST'])
def create_booking():
    """Create a new booking after validating input and checking for conflicts.

    Handles ``POST /bookings``. Expects a JSON body. Validation runs in order:
    body present -> required fields present -> datetimes parseable ->
    ``end_time`` after ``start_time`` -> no overlap with an existing scheduled
    booking (via :func:`check_overlap`). The new booking is always created with
    ``status='scheduled'``.

    Args:
        room_id (int): JSON body field. Target conference room. **Required.**
        organizer_id (int): JSON body field. Employee organizing the meeting.
            **Required.**
        start_time (str): JSON body field. ISO 8601 datetime. **Required.**
        end_time (str): JSON body field. ISO 8601 datetime, must be strictly
            after ``start_time``. **Required.**
        meeting_title (str, optional): JSON body field. Defaults to ``''``.
        attendees (int, optional): JSON body field. Defaults to ``1``.

    Returns:
        flask.Response: On success, a JSON envelope with ``data`` set to the
        created booking dict and ``status`` 201 (HTTP 201). Error envelopes:
        400 for missing body, a missing required field, a bad datetime, or
        ``end_time <= start_time``; 409 when the slot conflicts with an existing
        booking.

    Examples:
        A valid request creates the booking (HTTP 201)::

            >>> client = create_app().test_client()
            >>> resp = client.post('/bookings', json={
            ...     'room_id': 1, 'organizer_id': 1,
            ...     'start_time': '2025-12-01T09:00:00',
            ...     'end_time': '2025-12-01T09:30:00',
            ...     'meeting_title': 'Planning'})
            >>> resp.status_code
            201

        A reversed time range is rejected with HTTP 400::

            >>> resp = client.post('/bookings', json={
            ...     'room_id': 1, 'organizer_id': 1,
            ...     'start_time': '2025-12-01T10:00:00',
            ...     'end_time': '2025-12-01T09:00:00'})
            >>> resp.status_code
            400
    """
    data = request.get_json()
    if not data:
        return jsonify({'data': None, 'error': 'No data provided', 'status': 400}), 400
    required = ['room_id', 'organizer_id', 'start_time', 'end_time']
    for field in required:
        if field not in data:
            return jsonify({'data': None, 'error': f'Missing field: {field}', 'status': 400}), 400
    try:
        start = datetime.fromisoformat(data['start_time'])
        end = datetime.fromisoformat(data['end_time'])
    except ValueError:
        return jsonify({'data': None, 'error': 'Invalid datetime format. Use ISO 8601.', 'status': 400}), 400
    if end <= start:
        return jsonify({'data': None, 'error': 'end_time must be after start_time', 'status': 400}), 400
    if check_overlap(data['room_id'], start, end):
        return jsonify({'data': None, 'error': 'Time slot conflicts with existing booking', 'status': 409}), 409
    booking = Booking(
        room_id=data['room_id'],
        organizer_id=data['organizer_id'],
        start_time=start,
        end_time=end,
        meeting_title=data.get('meeting_title', ''),
        attendees=data.get('attendees', 1),
        status='scheduled'
    )
    db.session.add(booking)
    db.session.commit()
    return jsonify({'data': booking.to_dict(), 'error': None, 'status': 201}), 201

@bookings_bp.route('/bookings/<int:booking_id>', methods=['PUT'])
def reschedule_booking(booking_id):
    """Reschedule an existing booking to a new time range.

    Handles ``PUT /bookings/<booking_id>``. Updates only ``start_time`` and
    ``end_time`` (room and organizer are not changed). The conflict check
    excludes the booking itself via ``exclude_id`` so it does not collide with
    its own current slot.

    Args:
        booking_id (int): Primary key of the booking to reschedule, from the URL
            path.
        start_time (str): JSON body field. New ISO 8601 start. **Required.**
        end_time (str): JSON body field. New ISO 8601 end, must be strictly
            after ``start_time``. **Required.**

    Returns:
        flask.Response: On success, a JSON envelope with ``data`` set to the
        updated booking dict and ``status`` 200. Error envelopes: 404 if the
        booking does not exist; 400 for a missing body, a bad datetime, or
        ``end_time <= start_time``; 409 when the new slot conflicts with another
        scheduled booking.

    Examples:
        Move an existing booking to a free slot (HTTP 200)::

            >>> client = create_app().test_client()
            >>> resp = client.put('/bookings/1', json={
            ...     'start_time': '2025-12-05T14:00:00',
            ...     'end_time': '2025-12-05T15:00:00'})
            >>> resp.status_code
            200

        Rescheduling a booking that does not exist returns HTTP 404::

            >>> client.put('/bookings/99999', json={
            ...     'start_time': '2025-12-05T14:00:00',
            ...     'end_time': '2025-12-05T15:00:00'}).status_code
            404
    """
    booking = Booking.query.get(booking_id)
    if not booking:
        return jsonify({'data': None, 'error': 'Booking not found', 'status': 404}), 404
    data = request.get_json()
    if not data:
        return jsonify({'data': None, 'error': 'No data provided', 'status': 400}), 400
    try:
        start = datetime.fromisoformat(data['start_time'])
        end = datetime.fromisoformat(data['end_time'])
    except ValueError:
        return jsonify({'data': None, 'error': 'Invalid datetime format. Use ISO 8601.', 'status': 400}), 400
    if end <= start:
        return jsonify({'data': None, 'error': 'end_time must be after start_time', 'status': 400}), 400
    if check_overlap(booking.room_id, start, end, exclude_id=booking_id):
        return jsonify({'data': None, 'error': 'New time slot conflicts with existing booking', 'status': 409}), 409
    booking.start_time = start
    booking.end_time = end
    db.session.commit()
    return jsonify({'data': booking.to_dict(), 'error': None, 'status': 200})

@bookings_bp.route('/bookings/<int:booking_id>', methods=['DELETE'])
def cancel_booking(booking_id):
    """Cancel a booking via soft delete.

    Handles ``DELETE /bookings/<booking_id>``. Sets the booking's ``status`` to
    ``'cancelled'`` rather than removing the row, so the record is retained but
    no longer blocks its time slot (see :func:`check_overlap`). Cancelling an
    already-cancelled booking is idempotent.

    Args:
        booking_id (int): Primary key of the booking to cancel, from the URL
            path.

    Returns:
        flask.Response: On success, a JSON envelope with ``data`` set to the
        updated booking dict (``status`` field now ``'cancelled'``) and HTTP
        200. If no booking matches, a 404 envelope with ``error`` ``'Booking
        not found'`` (HTTP 404).

    Examples:
        Cancelling flips the booking's status to ``'cancelled'``::

            >>> client = create_app().test_client()
            >>> resp = client.delete('/bookings/1')
            >>> resp.get_json()['data']['status']
            'cancelled'

        Cancelling a nonexistent booking returns HTTP 404::

            >>> client.delete('/bookings/99999').status_code
            404
    """
    booking = Booking.query.get(booking_id)
    if not booking:
        return jsonify({'data': None, 'error': 'Booking not found', 'status': 404}), 404
    booking.status = 'cancelled'
    db.session.commit()
    return jsonify({'data': booking.to_dict(), 'error': None, 'status': 200})
