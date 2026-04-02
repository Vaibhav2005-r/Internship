"""Admin blueprint: station, route, train, and schedule management."""

import json

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for

from app.services.admin_service import AdminService
from app.utils.decorators import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ------------------------------------------------------------------
# Dashboard
# ------------------------------------------------------------------

@admin_bp.get("/dashboard")
@admin_required
def admin_dashboard():
    try:
        from app.services.report_service import ReportService
        stats = ReportService.get_dashboard_stats()
    except Exception:
        stats = {"bookings_today": 0, "revenue_today": 0, "total_trains": 0, "total_passengers": 0}
    return render_template("admin/dashboard.html", stats=stats)


# ------------------------------------------------------------------
# Stations
# ------------------------------------------------------------------

@admin_bp.route("/stations", methods=["GET", "POST"])
@admin_required
def manage_stations():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        name = request.form.get("name", "").strip()
        city = request.form.get("city", "").strip()
        if not (code and name and city):
            flash("All fields are required.", "error")
            return redirect(url_for("admin.manage_stations"))
        try:
            AdminService.create_station(code, name, city)
            flash(f"Station '{code}' created successfully.", "success")
        except ValueError as exc:
            flash(str(exc), "error")
        return redirect(url_for("admin.manage_stations"))

    stations = AdminService.get_all_stations()
    return render_template("admin/stations.html", stations=stations)


@admin_bp.delete("/stations/<int:station_id>")
@admin_required
def delete_station(station_id: int):
    try:
        AdminService.delete_station(station_id)
        return jsonify({"success": True, "message": "Station deleted."})
    except ValueError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400


# ------------------------------------------------------------------
# Routes
# ------------------------------------------------------------------

@admin_bp.route("/routes", methods=["GET", "POST"])
@admin_required
def manage_routes():
    if request.method == "POST":
        route_name = request.form.get("route_name", "").strip()
        origin_id = request.form.get("origin_id", "").strip()
        terminal_id = request.form.get("terminal_id", "").strip()
        stops_json = request.form.get("stops", "[]")

        if not (route_name and origin_id and terminal_id):
            flash("Route name, origin, and terminal are required.", "error")
            return redirect(url_for("admin.manage_routes"))

        try:
            stops = json.loads(stops_json) if stops_json else []
            route_id = AdminService.create_route(
                route_name, int(origin_id), int(terminal_id), stops
            )
            flash(f"Route '{route_name}' created (ID {route_id}).", "success")
        except (ValueError, Exception) as exc:
            flash(str(exc), "error")
        return redirect(url_for("admin.manage_routes"))

    routes = AdminService.get_all_routes()
    stations = AdminService.get_all_stations()
    return render_template("admin/routes.html", routes=routes, stations=stations)


@admin_bp.route("/routes/<int:route_id>/stops", methods=["GET", "POST"])
@admin_required
def manage_stops(route_id: int):
    if request.method == "POST":
        stop_id = request.form.get("stop_id", "").strip()
        distance_km = request.form.get("distance_km", "").strip()
        arrival_offset = request.form.get("arrival_offset", "").strip()
        departure_offset = request.form.get("departure_offset", "").strip()

        if not (stop_id and distance_km and arrival_offset and departure_offset):
            flash("All stop fields are required.", "error")
            return redirect(url_for("admin.manage_stops", route_id=route_id))

        try:
            AdminService.update_route_stop(
                int(stop_id),
                float(distance_km),
                int(arrival_offset),
                int(departure_offset),
            )
            flash("Stop updated successfully.", "success")
        except Exception as exc:
            flash(str(exc), "error")
        return redirect(url_for("admin.manage_stops", route_id=route_id))

    from app.extensions import db
    from sqlalchemy import text

    stops = db.session.execute(
        text(
            """
            SELECT rs.stop_id, rs.stop_sequence, rs.distance_from_origin_km,
                   rs.arrival_offset_min, rs.departure_offset_min,
                   s.station_name
            FROM route_stops rs
            JOIN stations s ON s.station_id = rs.station_id
            WHERE rs.route_id = :route_id
            ORDER BY rs.stop_sequence
            """
        ),
        {"route_id": route_id},
    ).mappings().fetchall()

    return render_template("admin/route_stops.html", stops=[dict(s) for s in stops], route_id=route_id)


# ------------------------------------------------------------------
# Trains
# ------------------------------------------------------------------

@admin_bp.route("/trains", methods=["GET", "POST"])
@admin_required
def manage_trains():
    if request.method == "POST":
        train_number = request.form.get("train_number", "").strip()
        train_name = request.form.get("train_name", "").strip()
        route_id = request.form.get("route_id", "").strip()
        coach_classes_json = request.form.get("coach_classes", "[]")

        if not (train_number and train_name and route_id):
            flash("Train number, name, and route are required.", "error")
            return redirect(url_for("admin.manage_trains"))

        try:
            coach_classes = json.loads(coach_classes_json) if coach_classes_json else []
            train_id = AdminService.create_train(
                train_number, train_name, int(route_id), coach_classes
            )
            flash(f"Train '{train_number}' created (ID {train_id}).", "success")
        except Exception as exc:
            flash(str(exc), "error")
        return redirect(url_for("admin.manage_trains"))

    trains = AdminService.get_all_trains()
    routes = AdminService.get_all_routes()
    return render_template("admin/trains.html", trains=trains, routes=routes)


# ------------------------------------------------------------------
# Schedules
# ------------------------------------------------------------------

@admin_bp.route("/schedules", methods=["GET", "POST"])
@admin_required
def manage_schedules():
    if request.method == "POST":
        train_id = request.form.get("train_id", "").strip()
        departure_date = request.form.get("departure_date", "").strip()
        departure_time = request.form.get("departure_time", "").strip()

        if not (train_id and departure_date and departure_time):
            flash("Train, date, and time are required.", "error")
            return redirect(url_for("admin.manage_schedules"))

        try:
            schedule_id = AdminService.create_schedule(
                int(train_id), departure_date, departure_time
            )
            flash(f"Schedule created (ID {schedule_id}).", "success")
        except ValueError as exc:
            flash(str(exc), "error")
        return redirect(url_for("admin.manage_schedules"))

    schedules = AdminService.get_all_schedules()
    trains = AdminService.get_all_trains()
    return render_template("admin/schedules.html", schedules=schedules, trains=trains)


@admin_bp.post("/schedules/<int:schedule_id>/cancel")
@admin_required
def cancel_schedule(schedule_id: int):
    try:
        AdminService.cancel_schedule(schedule_id)
        flash(f"Schedule {schedule_id} and all associated bookings have been cancelled.", "success")
    except Exception as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin.manage_schedules"))

# ------------------------------------------------------------------
# Reports
# ------------------------------------------------------------------

@admin_bp.get("/reports/bookings")
@admin_required
def report_bookings():
    train_id = request.args.get("train_id", type=int)
    date_from = request.args.get("date_from") or None
    date_to = request.args.get("date_to") or None
    class_id = request.args.get("class_id", type=int)

    from app.services.report_service import ReportService
    results = ReportService.get_booking_report(
        train_id=train_id,
        date_from=date_from,
        date_to=date_to,
        class_id=class_id
    )
    trains = AdminService.get_all_trains()
    
    from app.extensions import db
    from sqlalchemy import text
    classes = db.session.execute(text("SELECT class_id, class_name, train_id FROM coach_classes")).mappings().fetchall()

    return render_template(
        "admin/reports/bookings.html",
        results=results,
        trains=trains,
        classes=classes,
        train_id=train_id,
        date_from=date_from,
        date_to=date_to,
        class_id=class_id,
    )


@admin_bp.get("/reports/occupancy")
@admin_required
def report_occupancy():
    from app.services.report_service import ReportService
    results = ReportService.get_occupancy_report()
    return render_template("admin/reports/occupancy.html", results=results)


@admin_bp.get("/reports/revenue")
@admin_required
def report_revenue():
    date_from = request.args.get("date_from") or None
    date_to = request.args.get("date_to") or None
    class_id = request.args.get("class_id", type=int)

    from app.services.report_service import ReportService
    results = ReportService.get_revenue_report(
        date_from=date_from,
        date_to=date_to,
        class_id=class_id
    )
    from app.extensions import db
    from sqlalchemy import text
    classes = db.session.execute(text("SELECT class_id, class_name FROM coach_classes GROUP BY class_id, class_name")).mappings().fetchall()

    return render_template(
        "admin/reports/revenue.html",
        results=results,
        classes=classes,
        date_from=date_from,
        date_to=date_to,
        class_id=class_id,
    )
