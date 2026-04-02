"""Admin service: CRUD for stations, routes, trains, and schedules."""

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.extensions import db


# Seat number prefix mapping per coach class
_CLASS_PREFIX = {
    "Sleeper": "S",
    "AC_3Tier": "A",
    "AC_2Tier": "B",
    "First_Class": "F",
}


class AdminService:
    # ------------------------------------------------------------------
    # Station methods
    # ------------------------------------------------------------------

    @staticmethod
    def get_all_stations() -> list[dict]:
        """Return all stations as a list of dicts."""
        rows = db.session.execute(
            text("SELECT station_id, station_code, station_name, city FROM stations ORDER BY station_name")
        ).mappings().fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_station(code: str, name: str, city: str) -> int:
        """Insert a new station. Returns station_id. Raises ValueError on duplicate code."""
        try:
            result = db.session.execute(
                text(
                    "INSERT INTO stations (station_code, station_name, city) "
                    "VALUES (:code, :name, :city)"
                ),
                {"code": code, "name": name, "city": city},
            )
            db.session.commit()
            return result.lastrowid
        except IntegrityError:
            db.session.rollback()
            raise ValueError(
                f"A station with code '{code}' already exists."
            )

    @staticmethod
    def delete_station(station_id: int) -> None:
        """Delete a station. Raises ValueError if referenced by route_stops."""
        # Check for references before deleting (SQLite doesn't enforce FK by default)
        ref_count = db.session.execute(
            text("SELECT COUNT(*) FROM route_stops WHERE station_id = :sid"),
            {"sid": station_id},
        ).scalar()
        if ref_count and ref_count > 0:
            raise ValueError(
                f"Station {station_id} cannot be deleted because it is referenced by existing route stops."
            )
        # Also check routes (origin/terminal)
        route_ref = db.session.execute(
            text(
                "SELECT COUNT(*) FROM routes "
                "WHERE origin_station_id = :sid OR terminal_station_id = :sid"
            ),
            {"sid": station_id},
        ).scalar()
        if route_ref and route_ref > 0:
            raise ValueError(
                f"Station {station_id} cannot be deleted because it is used as an origin or terminal in existing routes."
            )
        db.session.execute(
            text("DELETE FROM stations WHERE station_id = :sid"),
            {"sid": station_id},
        )
        db.session.commit()

    # ------------------------------------------------------------------
    # Route methods
    # ------------------------------------------------------------------

    @staticmethod
    def get_all_routes() -> list[dict]:
        """Return all routes with origin/terminal station names."""
        rows = db.session.execute(
            text(
                """
                SELECT r.route_id, r.route_name,
                       r.origin_station_id, r.terminal_station_id,
                       os.station_name AS origin_name,
                       ts.station_name AS terminal_name
                FROM routes r
                JOIN stations os ON os.station_id = r.origin_station_id
                JOIN stations ts ON ts.station_id = r.terminal_station_id
                ORDER BY r.route_name
                """
            )
        ).mappings().fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_route(name: str, origin_id: int, terminal_id: int, stops: list[dict]) -> int:
        """Insert a route and all its stops in a single transaction.

        stops: list of dicts with keys:
            station_id, stop_sequence, distance_from_origin_km,
            arrival_offset_min, departure_offset_min
        Returns route_id.
        """
        try:
            result = db.session.execute(
                text(
                    "INSERT INTO routes (route_name, origin_station_id, terminal_station_id) "
                    "VALUES (:name, :origin_id, :terminal_id)"
                ),
                {"name": name, "origin_id": origin_id, "terminal_id": terminal_id},
            )
            route_id = result.lastrowid

            for stop in stops:
                db.session.execute(
                    text(
                        """
                        INSERT INTO route_stops
                            (route_id, station_id, stop_sequence,
                             distance_from_origin_km, arrival_offset_min, departure_offset_min)
                        VALUES
                            (:route_id, :station_id, :stop_sequence,
                             :distance_from_origin_km, :arrival_offset_min, :departure_offset_min)
                        """
                    ),
                    {
                        "route_id": route_id,
                        "station_id": stop["station_id"],
                        "stop_sequence": stop["stop_sequence"],
                        "distance_from_origin_km": stop["distance_from_origin_km"],
                        "arrival_offset_min": stop["arrival_offset_min"],
                        "departure_offset_min": stop["departure_offset_min"],
                    },
                )

            db.session.commit()
            return route_id
        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def update_route_stop(
        stop_id: int,
        distance_km: float,
        arrival_offset: int,
        departure_offset: int,
    ) -> None:
        """Update distance and time offsets for a route stop."""
        db.session.execute(
            text(
                """
                UPDATE route_stops
                SET distance_from_origin_km = :distance_km,
                    arrival_offset_min = :arrival_offset,
                    departure_offset_min = :departure_offset
                WHERE stop_id = :stop_id
                """
            ),
            {
                "stop_id": stop_id,
                "distance_km": distance_km,
                "arrival_offset": arrival_offset,
                "departure_offset": departure_offset,
            },
        )
        db.session.commit()

    # ------------------------------------------------------------------
    # Train methods
    # ------------------------------------------------------------------

    @staticmethod
    def get_all_trains() -> list[dict]:
        """Return all trains with route info."""
        rows = db.session.execute(
            text(
                """
                SELECT t.train_id, t.train_number, t.train_name,
                       t.route_id, r.route_name
                FROM trains t
                JOIN routes r ON r.route_id = t.route_id
                ORDER BY t.train_number
                """
            )
        ).mappings().fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_train(
        train_number: str,
        train_name: str,
        route_id: int,
        coach_classes: list[dict],
    ) -> int:
        """Insert train, coach_classes, and seats in a single transaction.

        coach_classes: list of dicts with keys: class_name, total_seats, fare_per_km
        Seat numbers: prefix + coach_number + '-' + seat_number_within_coach
            e.g. 'S1-1', 'S1-2', ..., 'A1-1', ...
        Returns train_id.
        """
        try:
            result = db.session.execute(
                text(
                    "INSERT INTO trains (train_number, train_name, route_id) "
                    "VALUES (:train_number, :train_name, :route_id)"
                ),
                {"train_number": train_number, "train_name": train_name, "route_id": route_id},
            )
            train_id = result.lastrowid

            for coach_num, cc in enumerate(coach_classes, start=1):
                class_name = cc["class_name"]
                total_seats = cc["total_seats"]
                fare_per_km = cc["fare_per_km"]
                prefix = _CLASS_PREFIX.get(class_name, "X")

                cc_result = db.session.execute(
                    text(
                        "INSERT INTO coach_classes (train_id, class_name, total_seats, fare_per_km) "
                        "VALUES (:train_id, :class_name, :total_seats, :fare_per_km)"
                    ),
                    {
                        "train_id": train_id,
                        "class_name": class_name,
                        "total_seats": total_seats,
                        "fare_per_km": fare_per_km,
                    },
                )
                class_id = cc_result.lastrowid

                for seat_num in range(1, total_seats + 1):
                    seat_number = f"{prefix}{coach_num}-{seat_num}"
                    db.session.execute(
                        text(
                            "INSERT INTO seats (class_id, seat_number) "
                            "VALUES (:class_id, :seat_number)"
                        ),
                        {"class_id": class_id, "seat_number": seat_number},
                    )

            db.session.commit()
            return train_id
        except Exception:
            db.session.rollback()
            raise

    # ------------------------------------------------------------------
    # Schedule methods
    # ------------------------------------------------------------------

    @staticmethod
    def get_all_schedules() -> list[dict]:
        """Return all schedules with train info."""
        rows = db.session.execute(
            text(
                """
                SELECT s.schedule_id, s.train_id, s.departure_date,
                       s.departure_time, s.status,
                       t.train_number, t.train_name
                FROM schedules s
                JOIN trains t ON t.train_id = s.train_id
                ORDER BY s.departure_date DESC, s.departure_time DESC
                """
            )
        ).mappings().fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_schedule(train_id: int, departure_date: str, departure_time: str) -> int:
        """Insert a schedule. Returns schedule_id. Raises ValueError on duplicate."""
        try:
            result = db.session.execute(
                text(
                    "INSERT INTO schedules (train_id, departure_date, departure_time, status) "
                    "VALUES (:train_id, :departure_date, :departure_time, 'Active')"
                ),
                {
                    "train_id": train_id,
                    "departure_date": departure_date,
                    "departure_time": departure_time,
                },
            )
            db.session.commit()
            return result.lastrowid
        except IntegrityError:
            db.session.rollback()
            raise ValueError(
                f"A schedule for train {train_id} on {departure_date} already exists."
            )

    @staticmethod
    def cancel_schedule(schedule_id: int) -> None:
        """Cancel a schedule and all its associated bookings in one transaction."""
        try:
            db.session.execute(
                text(
                    "UPDATE bookings SET status = 'Cancelled' "
                    "WHERE schedule_id = :schedule_id"
                ),
                {"schedule_id": schedule_id},
            )
            db.session.execute(
                text(
                    "UPDATE schedules SET status = 'Cancelled' "
                    "WHERE schedule_id = :schedule_id"
                ),
                {"schedule_id": schedule_id},
            )
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
