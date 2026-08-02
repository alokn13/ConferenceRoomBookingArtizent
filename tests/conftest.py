"""Shared pytest fixtures for the conference room booking test suite."""
import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from models import ConferenceRoom, Employee


@pytest.fixture
def client():
    """A Flask test client backed by a fresh in-memory SQLite database.

    The database is seeded with exactly one conference room and one employee
    (organizer) and no bookings. Each test gets an isolated database that is
    torn down afterwards.

    Yields:
        flask.testing.FlaskClient: A test client bound to the seeded app.
    """
    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
    })

    with app.app_context():
        db.create_all()

        room = ConferenceRoom(
            name='Test Room',
            capacity=10,
            location='Building A, Floor 1',
        )
        employee = Employee(
            name='Test Employee',
            email='test.employee@corp.com',
            department='Engineering',
        )
        db.session.add_all([room, employee])
        db.session.commit()

        yield app.test_client()

        db.session.remove()
        db.drop_all()
