"""Unit tests for BookingService.

Requirements: 6.1–7.4
"""

import pytest
from decimal import Decimal

from app.extensions import db
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _setup(app):
    """Create stations, route, train, schedule and return all relevant IDs."""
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
            [{"class_name": "Sleeper", "total_seats": 3, "fare_per_km": 0.5}],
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
        seat_ids = db.session.execute(
            db.text("SELECT seat_id FROM seats WHERE class_id = :cid ORDER BY seat_id"),
            {"cid": class_id},
        ).scalars().all()

        user_id = AuthService.register_user(
            "Test User", "test@example.com", "1234567890", "Pass1!"
        )

        return {
            "src_station_id": src_id,
            "dst_station_id": dst_id,
            "route_id": route_id,
            "train_id": train_id,
            "schedule_id": schedule_id,
            "class_id": class_id,
            "src_stop_id": src_stop_id,
            "dst_stop_id": dst_stop_id,
            "seat_ids": list(seat_ids),
            "user_id": user_id,
        }


_PASSENGER = [{"passenger_name": "Alice Smith", "age": 30, "gender": "F"}]


# ---------------------------------------------------------------------------
# create_booking tests
# ---------------------------------------------------------------------------

class TestCreateBooking:
    def test_confirmed_booking_created_successfully(self, app):
        """create_booking returns Confirmed status and a PNR."""
        ids = _setup(app)
        with app.app_context():
            result = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
        assert result["status"] == "Confirmed"
        assert len(result["pnr"]) == 10
        assert result["booking_id"] > 0

    def test_booking_inserts_passenger_record(self, app):
        """booking_passengers row is created for each passenger."""
        ids = _setup(app)
        with app.app_context():
            result = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
            count = db.session.execute(
                db.text("SELECT COUNT(*) FROM booking_passengers WHERE booking_id = :bid"),
                {"bid": result["booking_id"]},
            ).scalar()
        assert count == 1

    def test_booking_inserts_seat_record(self, app):
        """booking_seats row is created for each seat."""
        ids = _setup(app)
        with app.app_context():
            result = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
            count = db.session.execute(
                db.text("SELECT COUNT(*) FROM booking_seats WHERE booking_id = :bid"),
                {"bid": result["booking_id"]},
            ).scalar()
        assert count == 1

    def test_two_bookings_have_different_pnrs(self, app):
        """PNR is unique across bookings."""
        ids = _setup(app)
        with app.app_context():
            r1 = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
            r2 = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][1]],
            )
        assert r1["pnr"] != r2["pnr"]

    def test_fare_calculation_correct(self, app):
        """total_fare = distance * fare_per_km = 1400 * 0.5 = 700."""
        ids = _setup(app)
        with app.app_context():
            result = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
        assert result["total_fare"] == Decimal("700.00")

    def test_waitlist_when_class_is_full(self, app):
        """When all seats are taken, new booking gets Waitlisted status."""
        ids = _setup(app)
        with app.app_context():
            # Fill all 3 seats
            for i in range(3):
                BookingService.create_booking(
                    ids["user_id"], ids["schedule_id"], ids["class_id"],
                    ids["src_stop_id"], ids["dst_stop_id"],
                    _PASSENGER, [ids["seat_ids"][i]],
                )
            # 4th booking should be waitlisted
            result = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [],
            )
        assert result["status"] == "Waitlisted"

    def test_waitlisted_booking_has_no_seat_record(self, app):
        """Waitlisted bookings do not get booking_seats rows."""
        ids = _setup(app)
        with app.app_context():
            for i in range(3):
                BookingService.create_booking(
                    ids["user_id"], ids["schedule_id"], ids["class_id"],
                    ids["src_stop_id"], ids["dst_stop_id"],
                    _PASSENGER, [ids["seat_ids"][i]],
                )
            result = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [],
            )
            count = db.session.execute(
                db.text("SELECT COUNT(*) FROM booking_seats WHERE booking_id = :bid"),
                {"bid": result["booking_id"]},
            ).scalar()
        assert count == 0


# ---------------------------------------------------------------------------
# get_booking_by_pnr tests
# ---------------------------------------------------------------------------

class TestGetBookingByPnr:
    def test_returns_booking_for_valid_pnr(self, app):
        """get_booking_by_pnr returns a dict for a valid PNR."""
        ids = _setup(app)
        with app.app_context():
            result = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
            booking = BookingService.get_booking_by_pnr(result["pnr"])

        assert booking is not None
        assert booking["pnr"] == result["pnr"]
        assert booking["status"] == "Confirmed"

    def test_returns_none_for_unknown_pnr(self, app):
        """get_booking_by_pnr returns None for a PNR that doesn't exist."""
        with app.app_context():
            result = BookingService.get_booking_by_pnr("XXXXXXXXXX")
        assert result is None

    def test_includes_passenger_and_seat_data(self, app):
        """Returned dict includes passengers and seats lists."""
        ids = _setup(app)
        with app.app_context():
            result = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
            booking = BookingService.get_booking_by_pnr(result["pnr"])

        assert "passengers" in booking
        assert len(booking["passengers"]) == 1
        assert booking["passengers"][0]["passenger_name"] == "Alice Smith"
        assert "seats" in booking
        assert len(booking["seats"]) == 1

    def test_includes_train_and_station_info(self, app):
        """Returned dict includes train and station names."""
        ids = _setup(app)
        with app.app_context():
            result = BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
            booking = BookingService.get_booking_by_pnr(result["pnr"])

        assert booking["train_number"] == "12301"
        assert booking["source_station"] == "New Delhi"
        assert booking["dest_station"] == "Mumbai Central"


# ---------------------------------------------------------------------------
# get_booking_history tests
# ---------------------------------------------------------------------------

class TestGetBookingHistory:
    def test_returns_only_bookings_for_given_user(self, app):
        """Booking history contains only the requesting user's bookings."""
        ids = _setup(app)
        with app.app_context():
            # Create a second user
            user2_id = AuthService.register_user(
                "Bob Jones", "bob@example.com", "9999999999", "Pass2!"
            )
            # User 1 makes a booking
            BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
            # User 2 makes a booking
            BookingService.create_booking(
                user2_id, ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][1]],
            )

            history1 = BookingService.get_booking_history(ids["user_id"])
            history2 = BookingService.get_booking_history(user2_id)

        assert len(history1) == 1
        assert len(history2) == 1
        assert all(b["train_number"] == "12301" for b in history1)

    def test_returns_empty_list_for_user_with_no_bookings(self, app):
        """get_booking_history returns [] for a user with no bookings."""
        ids = _setup(app)
        with app.app_context():
            history = BookingService.get_booking_history(ids["user_id"])
        assert history == []

    def test_history_ordered_by_booked_at_desc(self, app):
        """Booking history is ordered newest first."""
        ids = _setup(app)
        with app.app_context():
            BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][0]],
            )
            BookingService.create_booking(
                ids["user_id"], ids["schedule_id"], ids["class_id"],
                ids["src_stop_id"], ids["dst_stop_id"],
                _PASSENGER, [ids["seat_ids"][1]],
            )
            history = BookingService.get_booking_history(ids["user_id"])

        assert len(history) == 2
        # Both bookings belong to the same user
        assert all(b["train_number"] == "12301" for b in history)
        # booked_at values should be in descending order (or equal if same second)
        dates = [str(b["booked_at"]) for b in history]
        assert dates == sorted(dates, reverse=True) or dates[0] == dates[1]
