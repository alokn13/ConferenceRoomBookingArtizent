"""
Seed the database with sample data for the workshop.
Run from the project root: python db/seed_data.py
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from models import ConferenceRoom, Employee, Booking
from datetime import datetime, timedelta

def seed():
    """Reset the database and populate it with sample workshop data.

    Builds an app via :func:`create_app`, then inside its context **drops all
    tables**, recreates them, and inserts a fixed sample set: 5 conference
    rooms, 10 employees, and 20 scheduled bookings spread across rooms and
    days. Progress is printed to stdout on completion.

    Warning:
        Destructive. ``db.drop_all()`` deletes all existing data before
        reseeding — never run this against a database whose contents you want to
        keep.

    Returns:
        None: The function performs its work as a side effect (writes to the
        SQLite database and prints a summary line).

    Examples:
        Run from the project root as a script::

            $ python db/seed_data.py
            ✓ Seeded 5 rooms, 10 employees, 20 bookings

        Or call it programmatically (e.g. from a test fixture)::

            >>> from db.seed_data import seed
            >>> seed()  # doctest: +SKIP
    """
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        rooms = [
            ConferenceRoom(name='Azure Hall', capacity=30, location='Building A, Floor 3'),
            ConferenceRoom(name='Quantum Room', capacity=12, location='Building A, Floor 2'),
            ConferenceRoom(name='Summit Space', capacity=50, location='Building B, Floor 1'),
            ConferenceRoom(name='Innovation Lab', capacity=8, location='Building C, Floor 4'),
            ConferenceRoom(name='Vision Center', capacity=20, location='Building A, Floor 1'),
        ]
        db.session.add_all(rooms)
        db.session.commit()

        employees = [
            Employee(name='Alice Thompson', email='alice.thompson@corp.com', department='Engineering'),
            Employee(name='Bob Martins', email='bob.martins@corp.com', department='Sales'),
            Employee(name='Carol White', email='carol.white@corp.com', department='Marketing'),
            Employee(name='David Kumar', email='david.kumar@corp.com', department='Engineering'),
            Employee(name='Emma Johnson', email='emma.johnson@corp.com', department='HR'),
            Employee(name='Frank Osei', email='frank.osei@corp.com', department='Finance'),
            Employee(name='Grace Li', email='grace.li@corp.com', department='Product'),
            Employee(name='Henry Patel', email='henry.patel@corp.com', department='Engineering'),
            Employee(name='Isabel Cruz', email='isabel.cruz@corp.com', department='Operations'),
            Employee(name='James Wright', email='james.wright@corp.com', department='Marketing'),
        ]
        db.session.add_all(employees)
        db.session.commit()

        base = datetime(2025, 7, 1, 9, 0)
        bookings = []
        slot_pairs = [
            (0, 0), (0, 1), (1, 0), (1, 2),
            (2, 1), (2, 3), (3, 0), (3, 4),
            (4, 2), (4, 3), (0, 4), (1, 5),
            (2, 6), (3, 7), (4, 8), (0, 9),
            (1, 1), (2, 2), (3, 3), (4, 4),
        ]
        for idx, (room_idx, emp_idx) in enumerate(slot_pairs):
            start = base + timedelta(days=idx // 4, hours=9 + (idx % 4) * 1)
            end = start + timedelta(minutes=30)
            booking = Booking(
                room_id=room_idx + 1,
                organizer_id=emp_idx + 1,
                start_time=start,
                end_time=end,
                meeting_title=f'Team Sync {idx + 1}',
                attendees=min(5 + idx % 5, 15),
                status='scheduled'
            )
            bookings.append(booking)
        db.session.add_all(bookings)
        db.session.commit()
        print(f"✓ Seeded {len(rooms)} rooms, {len(employees)} employees, {len(bookings)} bookings")

if __name__ == '__main__':
    seed()
