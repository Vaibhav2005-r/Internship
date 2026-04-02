"""Availability Engine service.

Provides train search, seat map, and fare calculation by executing
raw SQL queries loaded from app/db/sql/.

Requirements: 4.1–4.5, 5.1–5.5, 6.3
"""

from decimal import Decimal

from sqlalchemy import text

from app.extensions import db
from app.utils.sql_loader import load_sql


class AvailabilityEngine:
    """Service for querying train availability, seat maps, and fares."""

    @staticmethod
    def search_trains(source_station_id: int, dest_station_id: int, travel_date: str) -> list[dict]:
        """Search for trains between two stations on a given date.

        Args:
            source_station_id: ID of the departure station.
            dest_station_id: ID of the arrival station.
            travel_date: Date string in 'YYYY-MM-DD' format.

        Returns:
            List of dicts with train/schedule/class/availability info,
            ordered by departure_time ASC.
        """
        sql = load_sql("search_trains.sql")
        params = {
            "source_station_id": source_station_id,
            "dest_station_id": dest_station_id,
            "travel_date": travel_date,
        }
        result = db.session.execute(text(sql), params)
        return [dict(row._mapping) for row in result]

    @staticmethod
    def get_seat_map(schedule_id: int, class_id: int) -> list[dict]:
        """Return seat availability for a specific schedule and coach class.

        Args:
            schedule_id: ID of the schedule.
            class_id: ID of the coach class.

        Returns:
            List of dicts with seat_id, seat_number, and seat_status
            ('Available', 'Booked', or 'Waitlisted'), ordered by seat_number.
        """
        sql = load_sql("seat_map.sql")
        params = {
            "schedule_id": schedule_id,
            "class_id": class_id,
        }
        result = db.session.execute(text(sql), params)
        return [dict(row._mapping) for row in result]

    @staticmethod
    def calculate_fare(source_stop_id: int, dest_stop_id: int, class_id: int) -> Decimal:
        """Compute the fare for a journey between two stops in a given class.

        Args:
            source_stop_id: stop_id of the boarding stop.
            dest_stop_id: stop_id of the alighting stop.
            class_id: ID of the coach class.

        Returns:
            Decimal total fare.
        """
        sql = load_sql("calculate_fare.sql")
        params = {
            "source_stop_id": source_stop_id,
            "dest_stop_id": dest_stop_id,
            "class_id": class_id,
        }
        result = db.session.execute(text(sql), params)
        row = result.fetchone()
        if row is None:
            return Decimal("0.00")
        fare = row[0]
        return Decimal(str(fare)) if fare is not None else Decimal("0.00")
