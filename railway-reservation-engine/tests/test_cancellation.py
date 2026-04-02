"""Unit tests for CancellationService.

Requirements: 8.1–8.4
"""

import pytest
from datetime import datetime, date, time, timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch, call

from app.services.cancellation_service import CancellationService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_booking_row(
    booking_id=1,
    user_id=10,
    schedule_id=5,
    class_id=3,
    total_fare=Decimal("700.00"),
    status="Confirmed",
    departure_date=None,
    departure_time=None,
    refund_amount=None,
    hours_until_departure=48,
):
    """Build a mock mapping row for the initial SELECT in cancel_booking."""
    now = datetime.now()
    dep_dt = now + timedelta(hours=hours_until_departure)
    dep_date = departure_date or dep_dt.date()
    dep_time = departure_time or dep_dt.time()

    if refund_amount is None:
        if hours_until_departure > 24:
            refund_amount = round(float(total_fare) * 0.90, 2)
        else:
            refund_amount = round(float(total_fare) * 0.50, 2)

    row = MagicMock()
    row.__getitem__ = lambda self, key: {
        "booking_id": booking_id,
        "user_id": user_id,
        "schedule_id": schedule_id,
        "class_id": class_id,
        "total_fare": total_fare,
        "status": status,
        "departure_date": dep_date,
        "departure_time": dep_time,
        "refund_amount": refund_amount,
    }[key]
    return row


def _make_seat_rows(seat_ids):
    """Build mock fetchall rows for freed seat IDs."""
    return [(sid,) for sid in seat_ids]


# ---------------------------------------------------------------------------
# test_cancel_refund_full: >24h before departure → 90% refund
# ---------------------------------------------------------------------------

class TestCancelRefundFull:
    def test_refund_90_percent_when_more_than_24h_before_departure(self, app):
        """Cancellation >24h before departure returns 90% of total_fare."""
        total_fare = Decimal("700.00")
        expected_refund = Decimal("630.00")  # 700 * 0.90

        booking_row = _make_booking_row(
            total_fare=total_fare,
            hours_until_departure=48,
            refund_amount=630.00,
        )

        with app.app_context():
            with patch("app.services.cancellation_service.db") as mock_db:
                session = mock_db.session

                # Step 1: fetch booking row
                fetch_result = MagicMock()
                fetch_result.mappings.return_value.fetchone.return_value = booking_row

                # Step 3a: freed seats SELECT
                seats_result = MagicMock()
                seats_result.fetchall.return_value = _make_seat_rows([101])

                # Step 4: no waitlisted booking
                waitlist_result = MagicMock()
                waitlist_result.mappings.return_value.fetchone.return_value = None

                session.execute.side_effect = [
                    fetch_result,   # Step 1: SELECT booking
                    MagicMock(),    # Step 2: UPDATE status=Cancelled
                    seats_result,   # Step 3a: SELECT seat_ids
                    MagicMock(),    # Step 3b: DELETE booking_seats
                    waitlist_result,  # Step 4: SELECT waitlisted
                ]

                result = CancellationService.cancel_booking(1, 10)

        assert result["refund_amount"] == expected_refund
        assert result["promoted_booking_id"] is None
        session.commit.assert_called_once()
        session.rollback.assert_not_called()


# ---------------------------------------------------------------------------
# test_cancel_refund_partial: ≤24h before departure → 50% refund
# ---------------------------------------------------------------------------

class TestCancelRefundPartial:
    def test_refund_50_percent_when_within_24h_of_departure(self, app):
        """Cancellation ≤24h before departure returns 50% of total_fare."""
        total_fare = Decimal("700.00")
        expected_refund = Decimal("350.00")  # 700 * 0.50

        booking_row = _make_booking_row(
            total_fare=total_fare,
            hours_until_departure=12,
            refund_amount=350.00,
        )

        with app.app_context():
            with patch("app.services.cancellation_service.db") as mock_db:
                session = mock_db.session

                fetch_result = MagicMock()
                fetch_result.mappings.return_value.fetchone.return_value = booking_row

                seats_result = MagicMock()
                seats_result.fetchall.return_value = _make_seat_rows([202])

                waitlist_result = MagicMock()
                waitlist_result.mappings.return_value.fetchone.return_value = None

                session.execute.side_effect = [
                    fetch_result,
                    MagicMock(),
                    seats_result,
                    MagicMock(),
                    waitlist_result,
                ]

                result = CancellationService.cancel_booking(1, 10)

        assert result["refund_amount"] == expected_refund
        assert result["promoted_booking_id"] is None
        session.commit.assert_called_once()


# ---------------------------------------------------------------------------
# test_cancel_waitlist_promotion: cancelling promotes first waitlisted booking
# ---------------------------------------------------------------------------

class TestCancelWaitlistPromotion:
    def test_first_waitlisted_booking_is_promoted_to_confirmed(self, app):
        """Cancelling a confirmed booking promotes the first waitlisted booking."""
        booking_row = _make_booking_row(
            booking_id=1,
            user_id=10,
            schedule_id=5,
            class_id=3,
            total_fare=Decimal("700.00"),
            hours_until_departure=48,
            refund_amount=630.00,
        )

        waitlisted_row = MagicMock()
        waitlisted_row.__getitem__ = lambda self, key: {
            "booking_id": 99,
            "user_id": 20,
            "schedule_id": 5,
            "class_id": 3,
            "waitlist_position": 1,
        }[key]
        # Truthy check for `if waitlisted:`
        waitlisted_row.__bool__ = lambda self: True

        freed_seat_ids = [101, 102]

        with app.app_context():
            with patch("app.services.cancellation_service.db") as mock_db:
                session = mock_db.session

                fetch_result = MagicMock()
                fetch_result.mappings.return_value.fetchone.return_value = booking_row

                seats_result = MagicMock()
                seats_result.fetchall.return_value = _make_seat_rows(freed_seat_ids)

                waitlist_result = MagicMock()
                waitlist_result.mappings.return_value.fetchone.return_value = waitlisted_row

                # Two seat inserts for the promoted booking
                session.execute.side_effect = [
                    fetch_result,     # Step 1: SELECT booking
                    MagicMock(),      # Step 2: UPDATE cancelled
                    seats_result,     # Step 3a: SELECT freed seats
                    MagicMock(),      # Step 3b: DELETE booking_seats
                    waitlist_result,  # Step 4: SELECT waitlisted
                    MagicMock(),      # Step 5: UPDATE promoted to Confirmed
                    MagicMock(),      # Step 6a: INSERT booking_seat for seat 101
                    MagicMock(),      # Step 6b: INSERT booking_seat for seat 102
                ]

                result = CancellationService.cancel_booking(1, 10)

        assert result["promoted_booking_id"] == 99
        assert result["refund_amount"] == Decimal("630.00")
        session.commit.assert_called_once()

    def test_no_promotion_when_waitlist_is_empty(self, app):
        """When no waitlisted bookings exist, promoted_booking_id is None."""
        booking_row = _make_booking_row(hours_until_departure=48, refund_amount=630.00)

        with app.app_context():
            with patch("app.services.cancellation_service.db") as mock_db:
                session = mock_db.session

                fetch_result = MagicMock()
                fetch_result.mappings.return_value.fetchone.return_value = booking_row

                seats_result = MagicMock()
                seats_result.fetchall.return_value = []

                waitlist_result = MagicMock()
                waitlist_result.mappings.return_value.fetchone.return_value = None

                session.execute.side_effect = [
                    fetch_result,
                    MagicMock(),
                    seats_result,
                    MagicMock(),
                    waitlist_result,
                ]

                result = CancellationService.cancel_booking(1, 10)

        assert result["promoted_booking_id"] is None


# ---------------------------------------------------------------------------
# test_cancel_post_departure_rejected: raises ValueError after departure
# ---------------------------------------------------------------------------

class TestCancelPostDepartureRejected:
    def test_raises_value_error_when_departure_has_passed(self, app):
        """cancel_booking raises ValueError when train has already departed."""
        past_dt = datetime.now() - timedelta(hours=2)
        booking_row = _make_booking_row(
            departure_date=past_dt.date(),
            departure_time=past_dt.time(),
            hours_until_departure=-2,
            refund_amount=630.00,
        )

        with app.app_context():
            with patch("app.services.cancellation_service.db") as mock_db:
                session = mock_db.session

                fetch_result = MagicMock()
                fetch_result.mappings.return_value.fetchone.return_value = booking_row

                session.execute.return_value = fetch_result

                with pytest.raises(ValueError, match="departed"):
                    CancellationService.cancel_booking(1, 10)

        session.rollback.assert_called_once()
        session.commit.assert_not_called()


# ---------------------------------------------------------------------------
# test_cancel_wrong_user_rejected: raises ValueError for wrong user
# ---------------------------------------------------------------------------

class TestCancelWrongUserRejected:
    def test_raises_value_error_when_booking_belongs_to_different_user(self, app):
        """cancel_booking raises ValueError when user_id doesn't match booking owner."""
        booking_row = _make_booking_row(user_id=10, hours_until_departure=48, refund_amount=630.00)

        with app.app_context():
            with patch("app.services.cancellation_service.db") as mock_db:
                session = mock_db.session

                fetch_result = MagicMock()
                fetch_result.mappings.return_value.fetchone.return_value = booking_row

                session.execute.return_value = fetch_result

                # Pass user_id=99 but booking belongs to user_id=10
                with pytest.raises(ValueError, match="does not belong"):
                    CancellationService.cancel_booking(1, 99)

        session.rollback.assert_called_once()
        session.commit.assert_not_called()


# ---------------------------------------------------------------------------
# test_cancel_already_cancelled_rejected: raises ValueError if already cancelled
# ---------------------------------------------------------------------------

class TestCancelAlreadyCancelledRejected:
    def test_raises_value_error_when_booking_already_cancelled(self, app):
        """cancel_booking raises ValueError when booking status is already Cancelled."""
        booking_row = _make_booking_row(
            status="Cancelled",
            hours_until_departure=48,
            refund_amount=630.00,
        )

        with app.app_context():
            with patch("app.services.cancellation_service.db") as mock_db:
                session = mock_db.session

                fetch_result = MagicMock()
                fetch_result.mappings.return_value.fetchone.return_value = booking_row

                session.execute.return_value = fetch_result

                with pytest.raises(ValueError, match="already cancelled"):
                    CancellationService.cancel_booking(1, 10)

        session.rollback.assert_called_once()
        session.commit.assert_not_called()


# ---------------------------------------------------------------------------
# test_cancel_atomicity: rollback on unexpected exception
# ---------------------------------------------------------------------------

class TestCancelAtomicity:
    def test_rollback_called_on_unexpected_db_error(self, app):
        """cancel_booking rolls back the transaction when an unexpected error occurs."""
        booking_row = _make_booking_row(hours_until_departure=48, refund_amount=630.00)

        with app.app_context():
            with patch("app.services.cancellation_service.db") as mock_db:
                session = mock_db.session

                fetch_result = MagicMock()
                fetch_result.mappings.return_value.fetchone.return_value = booking_row

                # UPDATE succeeds, then SELECT freed seats raises an unexpected error
                session.execute.side_effect = [
                    fetch_result,
                    MagicMock(),          # UPDATE status=Cancelled
                    RuntimeError("DB connection lost"),  # SELECT freed seats fails
                ]

                with pytest.raises(RuntimeError, match="DB connection lost"):
                    CancellationService.cancel_booking(1, 10)

        session.rollback.assert_called_once()
        session.commit.assert_not_called()

    def test_booking_not_found_raises_value_error(self, app):
        """cancel_booking raises ValueError when booking_id doesn't exist."""
        with app.app_context():
            with patch("app.services.cancellation_service.db") as mock_db:
                session = mock_db.session

                fetch_result = MagicMock()
                fetch_result.mappings.return_value.fetchone.return_value = None

                session.execute.return_value = fetch_result

                with pytest.raises(ValueError, match="not found"):
                    CancellationService.cancel_booking(9999, 10)

        session.rollback.assert_called_once()
        session.commit.assert_not_called()
