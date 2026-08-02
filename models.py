from app import db
from datetime import datetime

class ConferenceRoom(db.Model):
    __tablename__ = 'conference_rooms'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    location = db.Column(db.String(100), nullable=False)
    bookings = db.relationship('Booking', backref='room', lazy=True)

    def to_dict(self):
        """Serialize this conference room to a JSON-safe dictionary.

        Returns:
            dict: The room's public fields with keys ``id`` (int), ``name``
            (str), ``capacity`` (int), and ``location`` (str).

        Examples:
            >>> room = ConferenceRoom(name='Azure Hall', capacity=30,
            ...                       location='Building A, Floor 3')
            >>> room.id = 1
            >>> room.to_dict()
            {'id': 1, 'name': 'Azure Hall', 'capacity': 30, 'location': 'Building A, Floor 3'}

            >>> lab = ConferenceRoom(name='Innovation Lab', capacity=8,
            ...                      location='Building C, Floor 4')
            >>> lab.id = 4
            >>> lab.to_dict()['capacity']
            8
        """
        return {'id': self.id, 'name': self.name, 'capacity': self.capacity, 'location': self.location}

class Employee(db.Model):
    __tablename__ = 'employees'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    department = db.Column(db.String(100), nullable=False)
    bookings = db.relationship('Booking', backref='organizer', lazy=True)

    def to_dict(self):
        """Serialize this employee to a JSON-safe dictionary.

        Returns:
            dict: The employee's public fields with keys ``id`` (int), ``name``
            (str), ``email`` (str), and ``department`` (str).

        Examples:
            >>> emp = Employee(name='Alice Thompson',
            ...                email='alice.thompson@corp.com',
            ...                department='Engineering')
            >>> emp.id = 1
            >>> emp.to_dict()
            {'id': 1, 'name': 'Alice Thompson', 'email': 'alice.thompson@corp.com', 'department': 'Engineering'}

            >>> emp.to_dict()['department']
            'Engineering'
        """
        return {'id': self.id, 'name': self.name, 'email': self.email, 'department': self.department}

class Booking(db.Model):
    __tablename__ = 'bookings'
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('conference_rooms.id'), nullable=False)
    organizer_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    meeting_title = db.Column(db.String(200))
    attendees = db.Column(db.Integer, default=1)
    status = db.Column(db.String(20), default='scheduled')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """Serialize this booking to a JSON-safe dictionary.

        ``start_time`` and ``end_time`` are converted to ISO 8601 strings via
        :meth:`datetime.datetime.isoformat`. Both must be set before calling
        this method (they are ``NOT NULL`` columns); calling it on an unsaved
        booking with unset times raises ``AttributeError``.

        Returns:
            dict: The booking's fields with keys ``id`` (int), ``room_id``
            (int), ``organizer_id`` (int), ``start_time`` (str, ISO 8601),
            ``end_time`` (str, ISO 8601), ``meeting_title`` (str | None),
            ``attendees`` (int), and ``status`` (str).

        Examples:
            >>> from datetime import datetime
            >>> b = Booking(room_id=1, organizer_id=1,
            ...             start_time=datetime(2025, 7, 1, 9, 0),
            ...             end_time=datetime(2025, 7, 1, 9, 30),
            ...             meeting_title='Team Sync', attendees=5,
            ...             status='scheduled')
            >>> b.id = 10
            >>> b.to_dict()['start_time']
            '2025-07-01T09:00:00'

            >>> b.to_dict()['status']
            'scheduled'
        """
        return {
            'id': self.id,
            'room_id': self.room_id,
            'organizer_id': self.organizer_id,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'meeting_title': self.meeting_title,
            'attendees': self.attendees,
            'status': self.status
        }
