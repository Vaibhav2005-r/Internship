"""Unit tests for AdminService.

Requirements: 2.1 – 3.5
"""

import pytest

from app.extensions import db
from app.services.admin_service import AdminService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_station(app, code="NDLS", name="New Delhi", city="Delhi"):
    with app.app_context():
        return AdminService.create_station(code, name, city)


def _make_route_with_stops(app, origin_id, terminal_id):
    """Create a simple 2-stop route and return route_id."""
    with app.app_context():
        stops = [
            {
                "station_id": origin_id,
                "stop_sequence": 1,
                "distance_from_origin_km": 0,
                "arrival_offset_min": 0,
                "departure_offset_min": 0,
            },
            {
                "station_id": terminal_id,
                "stop_sequence": 2,
                "distance_from_origin_km": 100,
                "arrival_offset_min": 120,
                "departure_offset_min": 125,
            },
        ]
        return AdminService.create_route("Test Route", origin_id, terminal_id, stops)


# ---------------------------------------------------------------------------
# Station tests
# ---------------------------------------------------------------------------

class TestCreateStation:
    def test_create_station_success(self, app):
        """Creating a station with a unique code returns a positive station_id."""
        with app.app_context():
            sid = AdminService.create_station("NDLS", "New Delhi", "Delhi")
            assert isinstance(sid, int)
            assert sid > 0

            row = db.session.execute(
                db.text("SELECT station_code, station_name, city FROM stations WHERE station_id = :sid"),
                {"sid": sid},
            ).mappings().fetchone()
            assert row["station_code"] == "NDLS"
            assert row["station_name"] == "New Delhi"
            assert row["city"] == "Delhi"

    def test_duplicate_station_code_raises_value_error(self, app):
        """Creating two stations with the same code raises ValueError."""
        with app.app_context():
            AdminService.create_station("NDLS", "New Delhi", "Delhi")
            with pytest.raises(ValueError, match="NDLS"):
                AdminService.create_station("NDLS", "New Delhi Duplicate", "Delhi")

    def test_duplicate_station_leaves_only_one_record(self, app):
        """After a duplicate-code error, exactly one station exists for that code."""
        with app.app_context():
            AdminService.create_station("NDLS", "New Delhi", "Delhi")
            try:
                AdminService.create_station("NDLS", "New Delhi 2", "Delhi")
            except ValueError:
                pass

            count = db.session.execute(
                db.text("SELECT COUNT(*) FROM stations WHERE station_code = :code"),
                {"code": "NDLS"},
            ).scalar()
            assert count == 1


class TestDeleteStation:
    def test_delete_station_when_referenced_raises_value_error(self, app):
        """Deleting a station referenced by route_stops raises ValueError."""
        with app.app_context():
            origin_id = AdminService.create_station("NDLS", "New Delhi", "Delhi")
            terminal_id = AdminService.create_station("BCT", "Mumbai Central", "Mumbai")
            _make_route_with_stops(app, origin_id, terminal_id)

            # origin_id is now referenced by route_stops — deletion must fail
            with pytest.raises(ValueError):
                AdminService.delete_station(origin_id)

            # Station should still exist
            count = db.session.execute(
                db.text("SELECT COUNT(*) FROM stations WHERE station_id = :sid"),
                {"sid": origin_id},
            ).scalar()
            assert count == 1

    def test_delete_unreferenced_station_succeeds(self, app):
        """Deleting a station not referenced by any route succeeds."""
        with app.app_context():
            sid = AdminService.create_station("XYZ", "Nowhere", "Nowhere City")
            AdminService.delete_station(sid)

            count = db.session.execute(
                db.text("SELECT COUNT(*) FROM stations WHERE station_id = :sid"),
                {"sid": sid},
            ).scalar()
            assert count == 0


# ---------------------------------------------------------------------------
# Route tests
# ---------------------------------------------------------------------------

class TestCreateRoute:
    def test_create_route_with_stops_atomicity(self, app):
        """All stops are inserted together with the route in one transaction."""
        with app.app_context():
            origin_id = AdminService.create_station("NDLS", "New Delhi", "Delhi")
            terminal_id = AdminService.create_station("BCT", "Mumbai Central", "Mumbai")
            mid_id = AdminService.create_station("AGC", "Agra Cantt", "Agra")

            stops = [
                {
                    "station_id": origin_id,
                    "stop_sequence": 1,
                    "distance_from_origin_km": 0,
                    "arrival_offset_min": 0,
                    "departure_offset_min": 0,
                },
                {
                    "station_id": mid_id,
                    "stop_sequence": 2,
                    "distance_from_origin_km": 200,
                    "arrival_offset_min": 120,
                    "departure_offset_min": 125,
                },
                {
                    "station_id": terminal_id,
                    "stop_sequence": 3,
                    "distance_from_origin_km": 1400,
                    "arrival_offset_min": 960,
                    "departure_offset_min": 965,
                },
            ]
            route_id = AdminService.create_route("Rajdhani Express Route", origin_id, terminal_id, stops)

            assert isinstance(route_id, int)
            assert route_id > 0

            stop_count = db.session.execute(
                db.text("SELECT COUNT(*) FROM route_stops WHERE route_id = :rid"),
                {"rid": route_id},
            ).scalar()
            assert stop_count == 3

    def test_create_route_atomicity_on_failure(self, app):
        """If a stop insert fails, neither the route nor any stops are committed."""
        with app.app_context():
            origin_id = AdminService.create_station("NDLS", "New Delhi", "Delhi")
            terminal_id = AdminService.create_station("BCT", "Mumbai Central", "Mumbai")

            # Duplicate stop_sequence will violate the UNIQUE constraint
            stops = [
                {
                    "station_id": origin_id,
                    "stop_sequence": 1,
                    "distance_from_origin_km": 0,
                    "arrival_offset_min": 0,
                    "departure_offset_min": 0,
                },
                {
                    "station_id": terminal_id,
                    "stop_sequence": 1,  # duplicate sequence — should fail
                    "distance_from_origin_km": 100,
                    "arrival_offset_min": 60,
                    "departure_offset_min": 65,
                },
            ]

            with pytest.raises(Exception):
                AdminService.create_route("Bad Route", origin_id, terminal_id, stops)

            # No route should have been committed
            route_count = db.session.execute(
                db.text("SELECT COUNT(*) FROM routes WHERE route_name = :name"),
                {"name": "Bad Route"},
            ).scalar()
            assert route_count == 0


# ---------------------------------------------------------------------------
# Train tests
# ---------------------------------------------------------------------------

class TestCreateTrain:
    def _setup_route(self, app):
        """Create two stations and a route, return route_id."""
        with app.app_context():
            origin_id = AdminService.create_station("NDLS", "New Delhi", "Delhi")
            terminal_id = AdminService.create_station("BCT", "Mumbai Central", "Mumbai")
            return _make_route_with_stops(app, origin_id, terminal_id)

    def test_create_train_seat_count_matches_total_seats(self, app):
        """Total seats inserted equals sum of total_seats across all coach classes."""
        route_id = self._setup_route(app)

        with app.app_context():
            coach_classes = [
                {"class_name": "Sleeper", "total_seats": 72, "fare_per_km": 0.5},
                {"class_name": "AC_3Tier", "total_seats": 64, "fare_per_km": 1.2},
            ]
            train_id = AdminService.create_train("12301", "Rajdhani Express", route_id, coach_classes)

            seat_count = db.session.execute(
                db.text(
                    """
                    SELECT COUNT(*) FROM seats s
                    JOIN coach_classes cc ON cc.class_id = s.class_id
                    WHERE cc.train_id = :train_id
                    """
                ),
                {"train_id": train_id},
            ).scalar()
            assert seat_count == 72 + 64

    def test_create_train_coach_classes_inserted(self, app):
        """Coach class rows are created for the train."""
        route_id = self._setup_route(app)

        with app.app_context():
            coach_classes = [
                {"class_name": "Sleeper", "total_seats": 10, "fare_per_km": 0.5},
                {"class_name": "First_Class", "total_seats": 5, "fare_per_km": 3.0},
            ]
            train_id = AdminService.create_train("12302", "Shatabdi Express", route_id, coach_classes)

            cc_count = db.session.execute(
                db.text("SELECT COUNT(*) FROM coach_classes WHERE train_id = :train_id"),
                {"train_id": train_id},
            ).scalar()
            assert cc_count == 2


# ---------------------------------------------------------------------------
# Schedule tests
# ---------------------------------------------------------------------------

class TestCreateSchedule:
    def _setup_train(self, app):
        """Create a minimal train and return train_id."""
        with app.app_context():
            origin_id = AdminService.create_station("NDLS", "New Delhi", "Delhi")
            terminal_id = AdminService.create_station("BCT", "Mumbai Central", "Mumbai")
            route_id = _make_route_with_stops(app, origin_id, terminal_id)
            return AdminService.create_train(
                "12301", "Rajdhani Express", route_id,
                [{"class_name": "Sleeper", "total_seats": 10, "fare_per_km": 0.5}]
            )

    def test_create_schedule_success(self, app):
        """Creating a schedule returns a positive schedule_id."""
        train_id = self._setup_train(app)

        with app.app_context():
            sid = AdminService.create_schedule(train_id, "2025-12-01", "08:00:00")
            assert isinstance(sid, int)
            assert sid > 0

            row = db.session.execute(
                db.text("SELECT status FROM schedules WHERE schedule_id = :sid"),
                {"sid": sid},
            ).mappings().fetchone()
            assert row["status"] == "Active"

    def test_duplicate_schedule_raises_value_error(self, app):
        """Creating two schedules for the same train+date raises ValueError."""
        train_id = self._setup_train(app)

        with app.app_context():
            AdminService.create_schedule(train_id, "2025-12-01", "08:00:00")
            with pytest.raises(ValueError):
                AdminService.create_schedule(train_id, "2025-12-01", "10:00:00")

    def test_duplicate_schedule_leaves_only_one_record(self, app):
        """After a duplicate schedule error, exactly one schedule exists for that train+date."""
        train_id = self._setup_train(app)

        with app.app_context():
            AdminService.create_schedule(train_id, "2025-12-01", "08:00:00")
            try:
                AdminService.create_schedule(train_id, "2025-12-01", "10:00:00")
            except ValueError:
                pass

            count = db.session.execute(
                db.text(
                    "SELECT COUNT(*) FROM schedules "
                    "WHERE train_id = :tid AND departure_date = :date"
                ),
                {"tid": train_id, "date": "2025-12-01"},
            ).scalar()
            assert count == 1


# ---------------------------------------------------------------------------
# Cancel schedule tests
# ---------------------------------------------------------------------------

class TestCancelSchedule:
    def _setup_schedule_with_bookings(self, app):
        """Create a train, schedule, and 3 confirmed bookings. Return (schedule_id, booking_ids)."""
        with app.app_context():
            # Create user
            from app.services.auth_service import AuthService
            user_id = AuthService.register_user("Test User", "test@example.com", "1234567890", "Pass1!")

            # Create stations, route, train
            origin_id = AdminService.create_station("NDLS", "New Delhi", "Delhi")
            terminal_id = AdminService.create_station("BCT", "Mumbai Central", "Mumbai")
            route_id = _make_route_with_stops(app, origin_id, terminal_id)
            train_id = AdminService.create_train(
                "12301", "Rajdhani Express", route_id,
                [{"class_name": "Sleeper", "total_seats": 10, "fare_per_km": 0.5}]
            )
            schedule_id = AdminService.create_schedule(train_id, "2025-12-01", "08:00:00")

            # Get class_id and stop ids
            class_id = db.session.execute(
                db.text("SELECT class_id FROM coach_classes WHERE train_id = :tid"),
                {"tid": train_id},
            ).scalar()
            src_stop_id = db.session.execute(
                db.text("SELECT stop_id FROM route_stops WHERE route_id = :rid AND stop_sequence = 1"),
                {"rid": route_id},
            ).scalar()
            dst_stop_id = db.session.execute(
                db.text("SELECT stop_id FROM route_stops WHERE route_id = :rid AND stop_sequence = 2"),
                {"rid": route_id},
            ).scalar()

            # Insert 3 bookings
            booking_ids = []
            for i in range(3):
                result = db.session.execute(
                    db.text(
                        """
                        INSERT INTO bookings
                            (pnr, user_id, schedule_id, class_id, source_stop_id, dest_stop_id,
                             total_fare, status)
                        VALUES
                            (:pnr, :user_id, :schedule_id, :class_id, :src, :dst, 500.00, 'Confirmed')
                        """
                    ),
                    {
                        "pnr": f"PNR{i:07d}",
                        "user_id": user_id,
                        "schedule_id": schedule_id,
                        "class_id": class_id,
                        "src": src_stop_id,
                        "dst": dst_stop_id,
                    },
                )
                booking_ids.append(result.lastrowid)
            db.session.commit()

            return schedule_id, booking_ids

    def test_cancel_schedule_updates_schedule_status(self, app):
        """Cancelling a schedule sets its status to Cancelled."""
        schedule_id, _ = self._setup_schedule_with_bookings(app)

        with app.app_context():
            AdminService.cancel_schedule(schedule_id)

            status = db.session.execute(
                db.text("SELECT status FROM schedules WHERE schedule_id = :sid"),
                {"sid": schedule_id},
            ).scalar()
            assert status == "Cancelled"

    def test_cancel_schedule_cancels_all_bookings(self, app):
        """Cancelling a schedule sets all associated bookings to Cancelled."""
        schedule_id, booking_ids = self._setup_schedule_with_bookings(app)

        with app.app_context():
            AdminService.cancel_schedule(schedule_id)

            cancelled_count = db.session.execute(
                db.text(
                    "SELECT COUNT(*) FROM bookings "
                    "WHERE schedule_id = :sid AND status = 'Cancelled'"
                ),
                {"sid": schedule_id},
            ).scalar()
            assert cancelled_count == len(booking_ids)

    def test_cancel_schedule_no_confirmed_bookings_remain(self, app):
        """After cancellation, no bookings for that schedule remain Confirmed."""
        schedule_id, _ = self._setup_schedule_with_bookings(app)

        with app.app_context():
            AdminService.cancel_schedule(schedule_id)

            confirmed_count = db.session.execute(
                db.text(
                    "SELECT COUNT(*) FROM bookings "
                    "WHERE schedule_id = :sid AND status = 'Confirmed'"
                ),
                {"sid": schedule_id},
            ).scalar()
            assert confirmed_count == 0
