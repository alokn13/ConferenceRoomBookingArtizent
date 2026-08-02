"""Endpoint tests for the bookings blueprint.

Uses the ``client`` fixture (conftest.py): an in-memory DB seeded with one room
(id 1), one organizer (id 1), and no bookings.
"""

VALID_START = '2025-07-01T09:00:00'
VALID_END = '2025-07-01T09:30:00'


def _create(client, start=VALID_START, end=VALID_END, **overrides):
    """POST a booking, returning the response. Room 1 / organizer 1 by default."""
    payload = {
        'room_id': 1,
        'organizer_id': 1,
        'start_time': start,
        'end_time': end,
        'meeting_title': 'Team Sync',
    }
    payload.update(overrides)
    return client.post('/bookings', json=payload)


# --- POST /bookings -------------------------------------------------------

def test_create_booking_success(client):
    resp = _create(client)
    assert resp.status_code == 201
    body = resp.get_json()
    assert body['error'] is None
    assert body['status'] == 201
    assert body['data']['room_id'] == 1
    assert body['data']['status'] == 'scheduled'


def test_create_booking_conflict_returns_409(client):
    assert _create(client).status_code == 201
    # Overlapping slot in the same room.
    resp = _create(client, start='2025-07-01T09:15:00', end='2025-07-01T09:45:00')
    assert resp.status_code == 409
    body = resp.get_json()
    assert body['data'] is None
    assert body['status'] == 409


def test_create_booking_missing_field_returns_400(client):
    resp = client.post('/bookings', json={
        'room_id': 1,
        'organizer_id': 1,
        'start_time': VALID_START,
        # end_time omitted
    })
    assert resp.status_code == 400
    assert resp.get_json()['error'] == 'Missing field: end_time'


# --- GET /bookings --------------------------------------------------------

def test_get_bookings_returns_list(client):
    _create(client)
    resp = client.get('/bookings')
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['status'] == 200
    assert isinstance(body['data'], list)
    assert len(body['data']) == 1


def test_get_bookings_filtered_by_room(client):
    _create(client)
    resp = client.get('/bookings?room_id=1')
    assert resp.status_code == 200
    assert all(b['room_id'] == 1 for b in resp.get_json()['data'])


def test_get_booking_not_found_returns_404(client):
    resp = client.get('/bookings/99999')
    assert resp.status_code == 404
    assert resp.get_json()['error'] == 'Booking not found'


# --- PUT /bookings/<id> ---------------------------------------------------

def test_reschedule_booking_success(client):
    booking_id = _create(client).get_json()['data']['id']
    resp = client.put(f'/bookings/{booking_id}', json={
        'start_time': '2025-07-01T14:00:00',
        'end_time': '2025-07-01T15:00:00',
    })
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['data']['start_time'] == '2025-07-01T14:00:00'
    assert body['data']['end_time'] == '2025-07-01T15:00:00'


def test_reschedule_booking_not_found_returns_404(client):
    resp = client.put('/bookings/99999', json={
        'start_time': '2025-07-01T14:00:00',
        'end_time': '2025-07-01T15:00:00',
    })
    assert resp.status_code == 404
    assert resp.get_json()['error'] == 'Booking not found'


# --- DELETE /bookings/<id> ------------------------------------------------

def test_cancel_booking_success(client):
    booking_id = _create(client).get_json()['data']['id']
    resp = client.delete(f'/bookings/{booking_id}')
    assert resp.status_code == 200
    assert resp.get_json()['data']['status'] == 'cancelled'


def test_cancel_booking_not_found_returns_404(client):
    resp = client.delete('/bookings/99999')
    assert resp.status_code == 404
    assert resp.get_json()['error'] == 'Booking not found'
