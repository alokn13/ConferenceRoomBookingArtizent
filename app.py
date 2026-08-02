from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

db = SQLAlchemy()

def create_app(config=None):
    """Build and configure the Flask application (application factory).

    Wires up SQLite via Flask-SQLAlchemy, initializes the shared ``db``
    instance, registers the ``bookings`` and ``rooms`` blueprints, adds the
    ``/health`` route, and creates any missing tables inside an app context.

    Returns:
        flask.Flask: A fully configured Flask app ready to serve requests or be
        handed an app context (e.g. by tests or ``db/seed_data.py``).

    Examples:
        Create an app and exercise it with the test client::

            >>> app = create_app()
            >>> client = app.test_client()
            >>> client.get('/health').get_json()
            {'status': 'ok', 'service': 'conference-room-booking'}

        Use the returned app's context to run database work directly::

            >>> app = create_app()
            >>> with app.app_context():
            ...     from models import ConferenceRoom
            ...     isinstance(ConferenceRoom.query.count(), int)
            True
    """
    app = Flask(__name__)
    base_dir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(base_dir, 'db', 'bookings.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'workshop-secret-key'

    if config:
        app.config.update(config)

    db.init_app(app)

    from routes.bookings import bookings_bp
    from routes.rooms import rooms_bp
    app.register_blueprint(bookings_bp)
    app.register_blueprint(rooms_bp)

    @app.route('/health')
    def health():
        """Liveness probe for the service.

        Returns:
            dict: A static payload ``{'status': 'ok', 'service':
            'conference-room-booking'}``, which Flask serializes to JSON with a
            200 status.

        Examples:
            >>> client = create_app().test_client()
            >>> resp = client.get('/health')
            >>> resp.status_code
            200

            >>> resp.get_json()['status']
            'ok'
        """
        return {'status': 'ok', 'service': 'conference-room-booking'}

    with app.app_context():
        db.create_all()

    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)
