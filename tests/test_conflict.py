"""Tests for utils.conflict.check_overlap.

An existing 09:00-10:00 scheduled booking in room 1 is the reference slot; each
test probes a proposed range against it. The ``client`` fixture (conftest.py)
provides an app context plus a seeded room 1 and organizer 1.
"""
from datetime import datetime

import pytest

from app import db
from models import Booking
from utils.conflict import check_overlap


def _add_booking(start, end, room_id=1, organizer_id=1, status='scheduled'):
    booking = Booking(
        room_id=room_id,
        organizer_id=organizer_id,
        start_time=start,
        end_time=end,
        meeting_title='Existing',
        attendees=1,
        status=status,
    )
    db.session.add(booking)
    db.session.commit()
    return booking


@pytest.fixture
def existing_booking(client):
    """Seed a 09:00-10:00 scheduled booking in room 1 and keep app context."""
    return _add_booking(datetime(2025, 7, 1, 9, 0), datetime(2025, 7, 1, 10, 0))


def test_no_overlap(existing_booking):
    # 11:00-12:00 is well clear of the 09:00-10:00 booking.
    assert check_overlap(1, datetime(2025, 7, 1, 11, 0),
                         datetime(2025, 7, 1, 12, 0)) is False


def test_exact_overlap(existing_booking):
    # Identical range to the existing booking.
    assert check_overlap(1, datetime(2025, 7, 1, 9, 0),
                         datetime(2025, 7, 1, 10, 0)) is True


def test_partial_overlap(existing_booking):
    # 09:30-10:30 straddles the tail of the existing booking.
    assert check_overlap(1, datetime(2025, 7, 1, 9, 30),
                         datetime(2025, 7, 1, 10, 30)) is True


def test_back_to_back_not_a_conflict(existing_booking):
    # Starts exactly when the existing booking ends.
    assert check_overlap(1, datetime(2025, 7, 1, 10, 0),
                         datetime(2025, 7, 1, 11, 0)) is False
    # Ends exactly when the existing booking starts.
    assert check_overlap(1, datetime(2025, 7, 1, 8, 0),
                         datetime(2025, 7, 1, 9, 0)) is False


def test_one_booking_fully_contains_another(existing_booking):
    # Proposed 08:00-11:00 fully contains the existing 09:00-10:00.
    assert check_overlap(1, datetime(2025, 7, 1, 8, 0),
                         datetime(2025, 7, 1, 11, 0)) is True
    # Proposed 09:15-09:45 is fully contained within the existing booking.
    assert check_overlap(1, datetime(2025, 7, 1, 9, 15),
                         datetime(2025, 7, 1, 9, 45)) is True
