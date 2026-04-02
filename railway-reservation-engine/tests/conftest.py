"""Shared pytest fixtures for the test suite."""

import pytest

from app import create_app
from app.extensions import db as _db


# SQLite-compatible schema (subset of the full MySQL schema)
_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     VARCHAR(120)  NOT NULL,
    email         VARCHAR(255)  NOT NULL UNIQUE,
    phone         VARCHAR(15)   NOT NULL,
    password_hash VARCHAR(255)  NOT NULL,
    role          VARCHAR(20)   NOT NULL DEFAULT 'passenger',
    created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stations (
    station_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    station_code  VARCHAR(10)  NOT NULL UNIQUE,
    station_name  VARCHAR(120) NOT NULL,
    city          VARCHAR(80)  NOT NULL
);

CREATE TABLE IF NOT EXISTS routes (
    route_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    route_name            VARCHAR(120) NOT NULL,
    origin_station_id     INTEGER NOT NULL,
    terminal_station_id   INTEGER NOT NULL,
    FOREIGN KEY (origin_station_id)   REFERENCES stations(station_id),
    FOREIGN KEY (terminal_station_id) REFERENCES stations(station_id)
);

CREATE TABLE IF NOT EXISTS route_stops (
    stop_id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    route_id                 INTEGER NOT NULL,
    station_id               INTEGER NOT NULL,
    stop_sequence            INTEGER NOT NULL,
    distance_from_origin_km  DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    arrival_offset_min       INTEGER NOT NULL DEFAULT 0,
    departure_offset_min     INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (route_id)   REFERENCES routes(route_id),
    FOREIGN KEY (station_id) REFERENCES stations(station_id),
    UNIQUE (route_id, stop_sequence)
);

CREATE TABLE IF NOT EXISTS trains (
    train_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    train_number VARCHAR(10)  NOT NULL UNIQUE,
    train_name   VARCHAR(120) NOT NULL,
    route_id     INTEGER NOT NULL,
    FOREIGN KEY (route_id) REFERENCES routes(route_id)
);

CREATE TABLE IF NOT EXISTS coach_classes (
    class_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    train_id    INTEGER NOT NULL,
    class_name  VARCHAR(20) NOT NULL,
    total_seats INTEGER NOT NULL,
    fare_per_km DECIMAL(6,4) NOT NULL,
    FOREIGN KEY (train_id) REFERENCES trains(train_id),
    UNIQUE (train_id, class_name)
);

CREATE TABLE IF NOT EXISTS seats (
    seat_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id    INTEGER NOT NULL,
    seat_number VARCHAR(10) NOT NULL,
    FOREIGN KEY (class_id) REFERENCES coach_classes(class_id),
    UNIQUE (class_id, seat_number)
);

CREATE TABLE IF NOT EXISTS schedules (
    schedule_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    train_id       INTEGER NOT NULL,
    departure_date DATE    NOT NULL,
    departure_time TIME    NOT NULL,
    status         VARCHAR(20) NOT NULL DEFAULT 'Active',
    FOREIGN KEY (train_id) REFERENCES trains(train_id),
    UNIQUE (train_id, departure_date)
);

CREATE TABLE IF NOT EXISTS bookings (
    booking_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    pnr               VARCHAR(10)  NOT NULL UNIQUE,
    user_id           INTEGER NOT NULL,
    schedule_id       INTEGER NOT NULL,
    class_id          INTEGER NOT NULL,
    source_stop_id    INTEGER NOT NULL,
    dest_stop_id      INTEGER NOT NULL,
    total_fare        DECIMAL(10,2) NOT NULL,
    status            VARCHAR(20) NOT NULL DEFAULT 'Confirmed',
    waitlist_position INTEGER NULL,
    booked_at         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)        REFERENCES users(user_id),
    FOREIGN KEY (schedule_id)    REFERENCES schedules(schedule_id),
    FOREIGN KEY (class_id)       REFERENCES coach_classes(class_id),
    FOREIGN KEY (source_stop_id) REFERENCES route_stops(stop_id),
    FOREIGN KEY (dest_stop_id)   REFERENCES route_stops(stop_id)
);

CREATE TABLE IF NOT EXISTS booking_passengers (
    bp_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id     INTEGER NOT NULL,
    passenger_name VARCHAR(120) NOT NULL,
    age            INTEGER NOT NULL,
    gender         VARCHAR(10) NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id)
);

CREATE TABLE IF NOT EXISTS booking_seats (
    bs_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    seat_id    INTEGER NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id),
    FOREIGN KEY (seat_id)    REFERENCES seats(seat_id),
    UNIQUE (seat_id, booking_id)
);
"""

# Tables to clean between tests (order matters for FK constraints)
_CLEAN_TABLES = [
    "booking_seats",
    "booking_passengers",
    "bookings",
    "seats",
    "coach_classes",
    "schedules",
    "trains",
    "route_stops",
    "routes",
    "stations",
    "users",
]


@pytest.fixture(scope="session")
def app():
    """Create a Flask app configured for testing with SQLite in-memory."""
    test_app = create_app("testing")
    with test_app.app_context():
        # SQLite requires each statement to be executed individually
        for statement in _SQLITE_SCHEMA.split(";"):
            stmt = statement.strip()
            if stmt:
                _db.session.execute(_db.text(stmt))
        _db.session.commit()
        yield test_app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture(autouse=True)
def clean_users(app):
    """Truncate all tables before each test for isolation."""
    with app.app_context():
        for table in _CLEAN_TABLES:
            _db.session.execute(_db.text(f"DELETE FROM {table}"))
        _db.session.commit()
    yield
