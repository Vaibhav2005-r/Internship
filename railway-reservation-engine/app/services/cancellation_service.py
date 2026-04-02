"""Cancellation service: cancel bookings, compute refunds, promote waitlist.

All data access uses raw SQL via SQLAlchemy text().
Requirements: 8.1–8.4
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import text

from app.extensions import db


class CancellationService:

    @staticmethod
    def cancel_booking(booking_id: int, user_id: int) -> dict:
        """Cancel a booking and handle refund + waitlist promotion.

        Steps (mirrors cancel_booking.sql documentation):
          1. Fetch booking with refund computation (verify ownership + departure check)
          2. UPDATE bookings SET status = 'Cancelled'
          3. DELETE booking_seats for the cancelled booking
          4. SELECT first Waitlisted booking for same schedule + class
          5. Promote that booking to Confirmed (if found)
          6. INSERT booking_seats for the promoted booking

        Args:
            booking_id: ID of the booking to cancel.
            user_id: ID of the requesting user (ownership check).

        Returns:
            Dict with:
              - refund_amount (Decimal)
              - promoted_booking_id (int or None)

        Raises:
            ValueError: If booking not found, doesn't belong to user_id,
                        departure has already passed, or status is already Cancelled.
        """
        try:
            # ------------------------------------------------------------------
            # Step 1: Fetch booking, verify ownership, compute refund
            # ------------------------------------------------------------------
            row = db.session.execute(
                text(
                    """
                    SELECT
                        b.booking_id,
                        b.user_id,
                        b.schedule_id,
                        b.class_id,
                        b.total_fare,
                        b.status,
                        s.departure_date,
                        s.departure_time,
                        CASE
                            WHEN TIMESTAMPDIFF(HOUR,
                                               NOW(),
                                               TIMESTAMP(s.departure_date, s.departure_time)) > 24
                                THEN ROUND(b.total_fare * 0.90, 2)
                            ELSE
                                ROUND(b.total_fare * 0.50, 2)
                        END AS refund_amount
                    FROM bookings b
                    JOIN schedules s ON s.schedule_id = b.schedule_id
                    WHERE b.booking_id = :booking_id
                    """
                ),
                {"booking_id": booking_id},
            ).mappings().fetchone()

            if row is None:
                raise ValueError(f"Booking {booking_id} not found.")

            if row["user_id"] != user_id:
                raise ValueError(
                    f"Booking {booking_id} does not belong to user {user_id}."
                )

            if row["status"] == "Cancelled":
                raise ValueError(f"Booking {booking_id} is already cancelled.")

            from datetime import timedelta
            if isinstance(row["departure_time"], timedelta):
                departure_dt = datetime.combine(row["departure_date"], datetime.min.time()) + row["departure_time"]
            else:
                departure_dt = datetime.combine(row["departure_date"], row["departure_time"])
            
            if datetime.now() >= departure_dt:
                raise ValueError(
                    "Cannot cancel booking after the train has departed."
                )

            schedule_id = row["schedule_id"]
            class_id = row["class_id"]
            refund_amount = Decimal(str(row["refund_amount"]))

            # ------------------------------------------------------------------
            # Step 2: Update booking status to Cancelled
            # ------------------------------------------------------------------
            db.session.execute(
                text(
                    """
                    UPDATE bookings
                    SET    status = 'Cancelled'
                    WHERE  booking_id = :booking_id
                    """
                ),
                {"booking_id": booking_id},
            )

            # ------------------------------------------------------------------
            # Step 3: Fetch freed seat IDs before deleting (needed for Step 6)
            # ------------------------------------------------------------------
            freed_seats = db.session.execute(
                text(
                    """
                    SELECT seat_id
                    FROM   booking_seats
                    WHERE  booking_id = :booking_id
                    """
                ),
                {"booking_id": booking_id},
            ).fetchall()
            freed_seat_ids = [r[0] for r in freed_seats]

            # ------------------------------------------------------------------
            # Step 3 (cont.): Delete booking_seats for the cancelled booking
            # ------------------------------------------------------------------
            db.session.execute(
                text(
                    """
                    DELETE FROM booking_seats
                    WHERE  booking_id = :booking_id
                    """
                ),
                {"booking_id": booking_id},
            )

            # ------------------------------------------------------------------
            # Step 4: Find first Waitlisted booking for same schedule + class
            # ------------------------------------------------------------------
            waitlisted = db.session.execute(
                text(
                    """
                    SELECT booking_id,
                           user_id,
                           schedule_id,
                           class_id,
                           waitlist_position
                    FROM   bookings
                    WHERE  schedule_id = :schedule_id
                      AND  class_id    = :class_id
                      AND  status      = 'Waitlisted'
                    ORDER  BY waitlist_position ASC
                    LIMIT  1
                    """
                ),
                {"schedule_id": schedule_id, "class_id": class_id},
            ).mappings().fetchone()

            promoted_booking_id = None

            if waitlisted:
                promoted_booking_id = waitlisted["booking_id"]

                # --------------------------------------------------------------
                # Step 5: Promote the waitlisted booking to Confirmed
                # --------------------------------------------------------------
                db.session.execute(
                    text(
                        """
                        UPDATE bookings
                        SET    status            = 'Confirmed',
                               waitlist_position = NULL
                        WHERE  booking_id        = :promoted_booking_id
                        """
                    ),
                    {"promoted_booking_id": promoted_booking_id},
                )

                # --------------------------------------------------------------
                # Step 6: Assign freed seats to the promoted booking
                # --------------------------------------------------------------
                for seat_id in freed_seat_ids:
                    db.session.execute(
                        text(
                            """
                            INSERT INTO booking_seats (booking_id, seat_id)
                            VALUES (:promoted_booking_id, :seat_id)
                            """
                        ),
                        {
                            "promoted_booking_id": promoted_booking_id,
                            "seat_id": seat_id,
                        },
                    )

            db.session.commit()
            return {
                "refund_amount": refund_amount,
                "promoted_booking_id": promoted_booking_id,
            }

        except ValueError:
            db.session.rollback()
            raise
        except Exception:
            db.session.rollback()
            raise
