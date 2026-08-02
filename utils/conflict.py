from models import Booking

def check_overlap(room_id, start_time, end_time, exclude_id=None):
    """Check whether a proposed booking slot conflicts with existing bookings.

    Determines if a time range would collide with any ``scheduled`` booking for
    a single conference room. Two bookings overlap when one starts before the
    other ends AND ends after the other starts. Strict ``<`` / ``>`` comparisons
    are used deliberately so that back-to-back bookings (e.g. 09:00-09:30
    followed by 09:30-10:00) share a boundary instant and are *not* treated as a
    conflict. Only bookings with ``status == 'scheduled'`` are considered;
    cancelled bookings never block a slot.

    Args:
        room_id (int): ID of the conference room whose schedule to check.
        start_time (datetime.datetime): Proposed booking start (naive, no tz).
        end_time (datetime.datetime): Proposed booking end (naive, no tz). Must
            be strictly after ``start_time``; callers are expected to validate
            this beforehand.
        exclude_id (int | None): Optional booking ID to exclude from the check.
            Used when rescheduling so a booking is not compared against itself.
            Defaults to ``None``.

    Returns:
        bool: ``True`` if the range conflicts with an existing scheduled
        booking, ``False`` if the slot is free.

    Examples:
        A slot that overlaps an existing 09:00-10:00 booking is reported busy::

            >>> from datetime import datetime
            >>> check_overlap(1, datetime(2025, 7, 1, 9, 30),
            ...                   datetime(2025, 7, 1, 10, 30))
            True

        A back-to-back slot starting exactly when the previous one ends is
        free, and rescheduling ignores the booking's own id::

            >>> check_overlap(1, datetime(2025, 7, 1, 10, 0),
            ...                   datetime(2025, 7, 1, 11, 0))
            False
            >>> check_overlap(1, datetime(2025, 7, 1, 9, 0),
            ...                   datetime(2025, 7, 1, 10, 0), exclude_id=42)
            False
    """
    query = Booking.query.filter(
        Booking.room_id == room_id,
        Booking.status == 'scheduled',
        Booking.start_time < end_time,
        Booking.end_time > start_time,
    )
    if exclude_id:
        query = query.filter(Booking.id != exclude_id)
    return query.first() is not None
