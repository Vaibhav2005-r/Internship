"""Booking service: create bookings, PNR lookup, booking history.

All data access uses raw SQL via SQLAlchemy text().
Requirements: 6.1–6.6, 7.1–7.4
"""

from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.services.availability_engine import AvailabilityEngine
from app.utils.pnr_generator import generate_pnr


class BookingService:

    @staticmethod
    def calculate_fare_for_booking(
        source_stop_id: int, dest_stop_id: int, class_id: int
    ) -> Decimal:
        """Delegate fare calculation to AvailabilityEngine."""
        return AvailabilityEngine.calculate_fare(source_stop_id, dest_stop_id, class_id)

    @staticmethod
    def create_booking(
        user_id: int,
        schedule_id: int,
        class_id: int,
        source_stop_id: int,
        dest_stop_id: int,
        passengers: list[dict],
        seat_ids: list[int],
    ) -> dict:
        """Create a booking within a single transaction.

        Args:
            user_id: ID of the booking user.
            schedule_id: ID of the schedule.
            class_id: ID of the coach class.
            source_stop_id: Boarding stop ID.
            dest_stop_id: Alighting stop ID.
            passengers: List of dicts with keys: passenger_name, age, gender.
            seat_ids: List of seat IDs requested (used for Confirmed bookings).

        Returns:
            Dict with booking_id, pnr, status, total_fare.

        Raises:
            Exception: On any DB error (transaction is rolled back).
        """
        total_fare = AvailabilityEngine.calculate_fare(
            source_stop_id, dest_stop_id, class_id
        )

        try:
            # --- Re-check availability ---
            row = db.session.execute(
                text(
                    """
                    SELECT cc.total_seats,
                           COALESCE(
                               (SELECT COUNT(*) FROM bookings
                                WHERE schedule_id = :schedule_id
                                  AND class_id = :class_id
                                  AND status = 'Confirmed'),
                               0
                           ) AS confirmed_count
                    FROM coach_classes cc
                    WHERE cc.class_id = :class_id
                    """
                ),
                {"schedule_id": schedule_id, "class_id": class_id},
            ).mappings().fetchone()

            total_seats = row["total_seats"] if row else 0
            confirmed_count = row["confirmed_count"] if row else 0

            if confirmed_count >= total_seats:
                # Waitlist
                waitlist_pos = db.session.execute(
                    text(
                        """
                        SELECT COALESCE(MAX(waitlist_position), 0) + 1
                        FROM bookings
                        WHERE schedule_id = :schedule_id
                          AND class_id = :class_id
                          AND status = 'Waitlisted'
                        """
                    ),
                    {"schedule_id": schedule_id, "class_id": class_id},
                ).scalar()

                pnr = generate_pnr()
                result = db.session.execute(
                    text(
                        """
                        INSERT INTO bookings
                            (pnr, user_id, schedule_id, class_id,
                             source_stop_id, dest_stop_id, total_fare,
                             status, waitlist_position)
                        VALUES
                            (:pnr, :user_id, :schedule_id, :class_id,
                             :source_stop_id, :dest_stop_id, :total_fare,
                             'Waitlisted', :waitlist_position)
                        """
                    ),
                    {
                        "pnr": pnr,
                        "user_id": user_id,
                        "schedule_id": schedule_id,
                        "class_id": class_id,
                        "source_stop_id": source_stop_id,
                        "dest_stop_id": dest_stop_id,
                        "total_fare": str(total_fare),
                        "waitlist_position": waitlist_pos,
                    },
                )
                booking_id = result.lastrowid

                for p in passengers:
                    db.session.execute(
                        text(
                            """
                            INSERT INTO booking_passengers
                                (booking_id, passenger_name, age, gender)
                            VALUES (:booking_id, :passenger_name, :age, :gender)
                            """
                        ),
                        {
                            "booking_id": booking_id,
                            "passenger_name": p["passenger_name"],
                            "age": p["age"],
                            "gender": p["gender"],
                        },
                    )

                db.session.commit()
                return {
                    "booking_id": booking_id,
                    "pnr": pnr,
                    "status": "Waitlisted",
                    "total_fare": total_fare,
                }

            # --- Confirmed booking ---
            pnr = generate_pnr()
            result = db.session.execute(
                text(
                    """
                    INSERT INTO bookings
                        (pnr, user_id, schedule_id, class_id,
                         source_stop_id, dest_stop_id, total_fare,
                         status, waitlist_position)
                    VALUES
                        (:pnr, :user_id, :schedule_id, :class_id,
                         :source_stop_id, :dest_stop_id, :total_fare,
                         'Confirmed', NULL)
                    """
                ),
                {
                    "pnr": pnr,
                    "user_id": user_id,
                    "schedule_id": schedule_id,
                    "class_id": class_id,
                    "source_stop_id": source_stop_id,
                    "dest_stop_id": dest_stop_id,
                    "total_fare": str(total_fare),
                },
            )
            booking_id = result.lastrowid

            for p in passengers:
                db.session.execute(
                    text(
                        """
                        INSERT INTO booking_passengers
                            (booking_id, passenger_name, age, gender)
                        VALUES (:booking_id, :passenger_name, :age, :gender)
                        """
                    ),
                    {
                        "booking_id": booking_id,
                        "passenger_name": p["passenger_name"],
                        "age": p["age"],
                        "gender": p["gender"],
                    },
                )

            for seat_id in seat_ids:
                db.session.execute(
                    text(
                        "INSERT INTO booking_seats (booking_id, seat_id) "
                        "VALUES (:booking_id, :seat_id)"
                    ),
                    {"booking_id": booking_id, "seat_id": seat_id},
                )

            db.session.commit()
            return {
                "booking_id": booking_id,
                "pnr": pnr,
                "status": "Confirmed",
                "total_fare": total_fare,
            }

        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def get_booking_by_pnr(pnr: str) -> dict | None:
        """Return full booking details for a PNR, or None if not found."""
        booking = db.session.execute(
            text(
                """
                SELECT b.booking_id, b.pnr, b.status, b.total_fare,
                       b.booked_at, b.waitlist_position,
                       t.train_number, t.train_name,
                       s.departure_date, s.departure_time,
                       cc.class_name,
                       src_st.station_name AS source_station,
                       dst_st.station_name AS dest_station
                FROM bookings b
                JOIN schedules s   ON s.schedule_id = b.schedule_id
                JOIN trains t      ON t.train_id = s.train_id
                JOIN coach_classes cc ON cc.class_id = b.class_id
                JOIN route_stops src_rs ON src_rs.stop_id = b.source_stop_id
                JOIN route_stops dst_rs ON dst_rs.stop_id = b.dest_stop_id
                JOIN stations src_st ON src_st.station_id = src_rs.station_id
                JOIN stations dst_st ON dst_st.station_id = dst_rs.station_id
                WHERE b.pnr = :pnr
                """
            ),
            {"pnr": pnr},
        ).mappings().fetchone()

        if booking is None:
            return None

        booking_id = booking["booking_id"]

        passengers = db.session.execute(
            text(
                """
                SELECT passenger_name, age, gender
                FROM booking_passengers
                WHERE booking_id = :booking_id
                """
            ),
            {"booking_id": booking_id},
        ).mappings().fetchall()

        seats = db.session.execute(
            text(
                """
                SELECT se.seat_number
                FROM booking_seats bs
                JOIN seats se ON se.seat_id = bs.seat_id
                WHERE bs.booking_id = :booking_id
                """
            ),
            {"booking_id": booking_id},
        ).mappings().fetchall()

        result = dict(booking)
        result["passengers"] = [dict(p) for p in passengers]
        result["seats"] = [dict(s) for s in seats]
        return result

    @staticmethod
    def get_booking_history(user_id: int) -> list[dict]:
        """Return all bookings for a user, ordered by booked_at DESC."""
        rows = db.session.execute(
            text(
                """
                SELECT b.booking_id, b.pnr, b.status, b.total_fare,
                       b.booked_at, b.waitlist_position,
                       t.train_number, t.train_name,
                       s.departure_date, s.departure_time,
                       cc.class_name,
                       src_st.station_name AS source_station,
                       dst_st.station_name AS dest_station
                FROM bookings b
                JOIN schedules s   ON s.schedule_id = b.schedule_id
                JOIN trains t      ON t.train_id = s.train_id
                JOIN coach_classes cc ON cc.class_id = b.class_id
                JOIN route_stops src_rs ON src_rs.stop_id = b.source_stop_id
                JOIN route_stops dst_rs ON dst_rs.stop_id = b.dest_stop_id
                JOIN stations src_st ON src_st.station_id = src_rs.station_id
                JOIN stations dst_st ON dst_st.station_id = dst_rs.station_id
                WHERE b.user_id = :user_id
                ORDER BY b.booked_at DESC
                """
            ),
            {"user_id": user_id},
        ).mappings().fetchall()
        return [dict(r) for r in rows]
