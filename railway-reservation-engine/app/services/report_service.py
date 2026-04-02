"""Report service: admin dashboard stats and booking/occupancy/revenue reports.

All data access uses raw SQL via SQLAlchemy text().
Requirements: 9.1–9.5
"""

from sqlalchemy import text

from app.extensions import db
from app.utils.sql_loader import load_sql


class ReportService:

    @staticmethod
    def get_dashboard_stats() -> dict:
        """Return four scalar aggregates for the admin dashboard.

        Returns:
            Dict with keys: bookings_today, revenue_today,
                            total_trains, total_passengers.
        """
        sql = load_sql("dashboard_stats.sql")
        row = db.session.execute(text(sql)).mappings().fetchone()
        return dict(row) if row else {
            "bookings_today": 0,
            "revenue_today": 0,
            "total_trains": 0,
            "total_passengers": 0,
        }

    @staticmethod
    def get_booking_report(
        train_id=None,
        date_from=None,
        date_to=None,
        class_id=None,
    ) -> list[dict]:
        """Return bookings with optional filters.

        Dynamically builds WHERE clauses based on which filters are provided.
        All parameters are optional — pass None to skip that filter.

        Args:
            train_id:  Filter by train ID (optional).
            date_from: Filter bookings on or after this date (optional).
            date_to:   Filter bookings on or before this date (optional).
            class_id:  Filter by coach class ID (optional).

        Returns:
            List of dicts with booking details.
        """
        base_sql = """
            SELECT
                b.booking_id,
                b.pnr,
                b.status,
                b.total_fare,
                b.booked_at,
                b.waitlist_position,
                t.train_id,
                t.train_number,
                t.train_name,
                s.departure_date,
                s.departure_time,
                cc.class_id,
                cc.class_name,
                COUNT(bp.bp_id) AS passenger_count
            FROM bookings b
            JOIN schedules       s   ON s.schedule_id = b.schedule_id
            JOIN trains          t   ON t.train_id    = s.train_id
            JOIN coach_classes   cc  ON cc.class_id   = b.class_id
            JOIN booking_passengers bp ON bp.booking_id = b.booking_id
        """

        conditions = []
        params = {}

        if train_id is not None:
            conditions.append("t.train_id = :train_id")
            params["train_id"] = train_id

        if date_from is not None:
            conditions.append("DATE(b.booked_at) >= :date_from")
            params["date_from"] = date_from

        if date_to is not None:
            conditions.append("DATE(b.booked_at) <= :date_to")
            params["date_to"] = date_to

        if class_id is not None:
            conditions.append("cc.class_id = :class_id")
            params["class_id"] = class_id

        if conditions:
            base_sql += " WHERE " + " AND ".join(conditions)

        base_sql += """
            GROUP BY
                b.booking_id,
                b.pnr,
                b.status,
                b.total_fare,
                b.booked_at,
                b.waitlist_position,
                t.train_id,
                t.train_number,
                t.train_name,
                s.departure_date,
                s.departure_time,
                cc.class_id,
                cc.class_name
            ORDER BY b.booked_at DESC
        """

        rows = db.session.execute(text(base_sql), params).mappings().fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_occupancy_report() -> list[dict]:
        """Return per-schedule, per-class occupancy breakdown.

        Returns:
            List of dicts with train, class, date, total_seats,
            confirmed_bookings, and occupancy_pct.
        """
        sql = load_sql("occupancy_report.sql")
        rows = db.session.execute(text(sql)).mappings().fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_revenue_report(
        date_from=None,
        date_to=None,
        class_id=None,
    ) -> list[dict]:
        """Return revenue grouped by coach class for a given date range.

        Args:
            date_from: Start date for the report (optional, defaults to '1970-01-01').
            date_to:   End date for the report (optional, defaults to today).
            class_id:  Filter by coach class ID; None includes all classes.

        Returns:
            List of dicts with class_name, booking_count, total_revenue.
        """
        sql = load_sql("revenue_report.sql")

        # Provide sensible defaults so the SQL bind params are always satisfied
        params = {
            "date_from": date_from if date_from is not None else "1970-01-01",
            "date_to": date_to if date_to is not None else "9999-12-31",
            "class_id": class_id,  # NULL is handled by the SQL: (:class_id IS NULL OR ...)
        }

        rows = db.session.execute(text(sql), params).mappings().fetchall()
        return [dict(r) for r in rows]
