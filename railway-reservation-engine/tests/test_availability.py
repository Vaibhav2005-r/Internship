"""Unit tests for AvailabilityEngine.

Requirements: 4.1–5.5, 6.3
"""

import pytest
from decimal import Decimal

from app.extensions import db
from app.services.admin_service import AdminService
from app.services.availability_engine import AvailabilityEngine


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_two_station_setup(app):
    """Create two stations, a route with stops, a train, and a schedule.

    Returns a dict with all relevant IDs.
    """
    with app.app_context():
        src_id = AdminService.create_station("NDLS", "New Delhi", "Delhi")
        dst_id = AdminService.create_station("BCT", "Mumbai Central", "Mumbai")

        stops = [
            {
                "station_id": src_id,
                "stop_sequence": 1,
                "distance_from_origin_km": 0,
                "arrival_offset_min": 0,
                "departure_offset_min": 0,
            },
            {
                "station_id": dst_id,
                "stop_sequence": 2,
                "distance_from_origin_km": 1400,
                "arrival_offset_min": 960,
                "departure_offset_min": 965,
            },
        ]
        route_id = AdminService.create_route("Rajdhani Route", src_id, dst_id, stops)
        train_id = AdminService.create_train(
            "12301", "Rajdhani Express", route_id,
            [{"class_name": "Sleeper", "total_seats": 5, "fare_per_km": 0.5}],
        )
        schedule_id = AdminService.create_schedule(train_id, "2025-12-01", "08:00:00")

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

        return {
            "src_station_id": src_id,
            "dst_station_id": dst_id,
            "route_id": route_id,
            "train_id": train_id,
            "schedule_id": schedule_id,
            "class_id": class_id,
            "src_stop_id": src_stop_id,
            "dst_stop_id": dst_stop_id,
        }


def _make_user(app):
    with app.app_context():
        from app.services.auth_service import AuthService
        return AuthService.register_user("Test User", "test@example.com", "1234567890", "Pass1!")


def _insert_booking(app, schedule_id, class_id, src_stop_id, dst_stop_id, user_id, pnr, status="Confirmed"):
    with app.app_context():
        result = db.session.execute(
            db.text(
                """
                INSERT INTO bookings
                    (pnr, user_id, schedule_id, class_id, source_stop_id, dest_stop_id,
                     total_fare, status)
                VALUES
                    (:pnr, :user_id, :schedule_id, :class_id, :src, :dst, 700.00, :status)
                """
            ),
            {
                "pnr": pnr,
                "user_id": user_id,
                "schedule_id": schedule_id,
                "class_id": class_id,
                "src": src_stop_id,
                "dst": dst_stop_id,
                "status": status,
            },
        )
        db.session.commit()
        return result.lastrowid


# ---------------------------------------------------------------------------
# search_trains tests
# ---------------------------------------------------------------------------

class TestSearchTrains:
    def test_search_returns_train_for_valid_route_and_date(self, app):
        """search_trains returns at least one result for a valid route and date."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            results = AvailabilityEngine.search_trains(
                ids["src_station_id"], ids["dst_station_id"], "2025-12-01"
            )
            assert len(results) >= 1
            assert results[0]["train_number"] == "12301"

    def test_search_returns_empty_list_when_no_trains_match(self, app):
        """search_trains returns [] when no trains run on the given date."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            results = AvailabilityEngine.search_trains(
                ids["src_station_id"], ids["dst_station_id"], "2099-01-01"
            )
            assert results == []

    def test_search_returns_empty_list_for_reversed_direction(self, app):
        """search_trains returns [] when source and destination are swapped (wrong direction)."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            # Destination before source in stop sequence — should return nothing
            results = AvailabilityEngine.search_trains(
                ids["dst_station_id"], ids["src_station_id"], "2025-12-01"
            )
            assert results == []

    def test_search_available_seats_arithmetic(self, app):
        """available_seats = total_seats - confirmed bookings count."""
        ids = _make_two_station_setup(app)
        user_id = _make_user(app)

        # Insert 2 confirmed bookings
        _insert_booking(app, ids["schedule_id"], ids["class_id"],
                        ids["src_stop_id"], ids["dst_stop_id"], user_id, "PNR0000001")
        _insert_booking(app, ids["schedule_id"], ids["class_id"],
                        ids["src_stop_id"], ids["dst_stop_id"], user_id, "PNR0000002")

        with app.app_context():
            results = AvailabilityEngine.search_trains(
                ids["src_station_id"], ids["dst_station_id"], "2025-12-01"
            )
            assert len(results) == 1
            row = results[0]
            assert row["total_seats"] == 5
            assert row["available_seats"] == 3  # 5 - 2

    def test_search_waitlisted_bookings_not_counted_in_available_seats(self, app):
        """Waitlisted bookings do not reduce available_seats."""
        ids = _make_two_station_setup(app)
        user_id = _make_user(app)

        # 1 confirmed + 1 waitlisted
        _insert_booking(app, ids["schedule_id"], ids["class_id"],
                        ids["src_stop_id"], ids["dst_stop_id"], user_id, "PNR0000001", "Confirmed")
        _insert_booking(app, ids["schedule_id"], ids["class_id"],
                        ids["src_stop_id"], ids["dst_stop_id"], user_id, "PNR0000002", "Waitlisted")

        with app.app_context():
            results = AvailabilityEngine.search_trains(
                ids["src_station_id"], ids["dst_station_id"], "2025-12-01"
            )
            assert len(results) == 1
            # Only confirmed booking reduces available seats
            assert results[0]["available_seats"] == 4  # 5 - 1

    def test_search_results_ordered_by_departure_time_asc(self, app):
        """Results are ordered by departure_time ascending."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            # Add a second train on the same route departing later
            train_id2 = AdminService.create_train(
                "12302", "Shatabdi Express", ids["route_id"],
                [{"class_name": "Sleeper", "total_seats": 3, "fare_per_km": 0.5}],
            )
            AdminService.create_schedule(train_id2, "2025-12-01", "14:00:00")

            results = AvailabilityEngine.search_trains(
                ids["src_station_id"], ids["dst_station_id"], "2025-12-01"
            )
            assert len(results) >= 2
            times = [r["departure_time"] for r in results]
            assert times == sorted(times)

    def test_search_excludes_cancelled_schedules(self, app):
        """Cancelled schedules are not returned in search results."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            AdminService.cancel_schedule(ids["schedule_id"])

            results = AvailabilityEngine.search_trains(
                ids["src_station_id"], ids["dst_station_id"], "2025-12-01"
            )
            assert results == []


# ---------------------------------------------------------------------------
# get_seat_map tests
# ---------------------------------------------------------------------------

class TestGetSeatMap:
    def test_seat_map_returns_all_seats_for_class(self, app):
        """get_seat_map returns one entry per seat in the class."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            seats = AvailabilityEngine.get_seat_map(ids["schedule_id"], ids["class_id"])
            assert len(seats) == 5  # total_seats = 5

    def test_seat_map_all_available_when_no_bookings(self, app):
        """All seats show 'Available' when there are no bookings."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            seats = AvailabilityEngine.get_seat_map(ids["schedule_id"], ids["class_id"])
            statuses = {s["seat_status"] for s in seats}
            assert statuses == {"Available"}

    def test_seat_map_shows_booked_status_for_confirmed_booking(self, app):
        """A seat linked to a Confirmed booking shows 'Booked'."""
        ids = _make_two_station_setup(app)
        user_id = _make_user(app)

        with app.app_context():
            # Get first seat
            seat_id = db.session.execute(
                db.text("SELECT seat_id FROM seats WHERE class_id = :cid ORDER BY seat_id LIMIT 1"),
                {"cid": ids["class_id"]},
            ).scalar()

            # Insert a confirmed booking and link the seat
            booking_id = _insert_booking(
                app, ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"], user_id, "PNR0000001", "Confirmed"
            )
            with app.app_context():
                db.session.execute(
                    db.text("INSERT INTO booking_seats (booking_id, seat_id) VALUES (:bid, :sid)"),
                    {"bid": booking_id, "sid": seat_id},
                )
                db.session.commit()

            seats = AvailabilityEngine.get_seat_map(ids["schedule_id"], ids["class_id"])
            booked = [s for s in seats if s["seat_id"] == seat_id]
            assert len(booked) == 1
            assert booked[0]["seat_status"] == "Booked"

    def test_seat_map_shows_waitlisted_status(self, app):
        """A seat linked to a Waitlisted booking shows 'Waitlisted'."""
        ids = _make_two_station_setup(app)
        user_id = _make_user(app)

        with app.app_context():
            seat_id = db.session.execute(
                db.text("SELECT seat_id FROM seats WHERE class_id = :cid ORDER BY seat_id LIMIT 1"),
                {"cid": ids["class_id"]},
            ).scalar()

            booking_id = _insert_booking(
                app, ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"], user_id, "PNR0000001", "Waitlisted"
            )
            with app.app_context():
                db.session.execute(
                    db.text("INSERT INTO booking_seats (booking_id, seat_id) VALUES (:bid, :sid)"),
                    {"bid": booking_id, "sid": seat_id},
                )
                db.session.commit()

            seats = AvailabilityEngine.get_seat_map(ids["schedule_id"], ids["class_id"])
            target = [s for s in seats if s["seat_id"] == seat_id]
            assert len(target) == 1
            assert target[0]["seat_status"] == "Waitlisted"

    def test_seat_map_unbooked_seats_remain_available(self, app):
        """Seats not linked to any booking remain 'Available'."""
        ids = _make_two_station_setup(app)
        user_id = _make_user(app)

        with app.app_context():
            seat_ids = db.session.execute(
                db.text("SELECT seat_id FROM seats WHERE class_id = :cid ORDER BY seat_id"),
                {"cid": ids["class_id"]},
            ).scalars().all()

            # Book only the first seat
            booking_id = _insert_booking(
                app, ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"], user_id, "PNR0000001", "Confirmed"
            )
            with app.app_context():
                db.session.execute(
                    db.text("INSERT INTO booking_seats (booking_id, seat_id) VALUES (:bid, :sid)"),
                    {"bid": booking_id, "sid": seat_ids[0]},
                )
                db.session.commit()

            seats = AvailabilityEngine.get_seat_map(ids["schedule_id"], ids["class_id"])
            available = [s for s in seats if s["seat_status"] == "Available"]
            assert len(available) == 4  # 5 total - 1 booked


# ---------------------------------------------------------------------------
# calculate_fare tests
# ---------------------------------------------------------------------------

class TestCalculateFare:
    def test_calculate_fare_returns_correct_value(self, app):
        """Fare = distance * fare_per_km."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            # distance = 1400 km, fare_per_km = 0.5 → 700.00
            fare = AvailabilityEngine.calculate_fare(
                ids["src_stop_id"], ids["dst_stop_id"], ids["class_id"]
            )
            assert fare == Decimal("700.00")

    def test_calculate_fare_returns_decimal(self, app):
        """calculate_fare returns a Decimal instance."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            fare = AvailabilityEngine.calculate_fare(
                ids["src_stop_id"], ids["dst_stop_id"], ids["class_id"]
            )
            assert isinstance(fare, Decimal)

    def test_calculate_fare_zero_for_same_stop(self, app):
        """Fare is zero when source and destination are the same stop."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            fare = AvailabilityEngine.calculate_fare(
                ids["src_stop_id"], ids["src_stop_id"], ids["class_id"]
            )
            assert fare == Decimal("0.00")

    def test_calculate_fare_varies_by_class(self, app):
        """Different coach classes produce different fares for the same journey."""
        ids = _make_two_station_setup(app)

        with app.app_context():
            # Add a second class with a higher fare_per_km
            db.session.execute(
                db.text(
                    "INSERT INTO coach_classes (train_id, class_name, total_seats, fare_per_km) "
                    "VALUES (:tid, 'AC_3Tier', 3, 1.2)"
                ),
                {"tid": ids["train_id"]},
            )
            db.session.commit()

            ac_class_id = db.session.execute(
                db.text(
                    "SELECT class_id FROM coach_classes WHERE train_id = :tid AND class_name = 'AC_3Tier'"
                ),
                {"tid": ids["train_id"]},
            ).scalar()

            sleeper_fare = AvailabilityEngine.calculate_fare(
                ids["src_stop_id"], ids["dst_stop_id"], ids["class_id"]
            )
            ac_fare = AvailabilityEngine.calculate_fare(
                ids["src_stop_id"], ids["dst_stop_id"], ac_class_id
            )
            assert ac_fare > sleeper_fare
