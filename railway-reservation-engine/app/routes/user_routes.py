"""User blueprint: search, booking, PNR, dashboard, cancellation.

Requirements: 4.1–7.4, 10.1–10.6
"""

from flask import (
    Blueprint,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import text

from app.extensions import db
from app.services.admin_service import AdminService
from app.services.availability_engine import AvailabilityEngine
from app.services.booking_service import BookingService
from app.services.cancellation_service import CancellationService
from app.utils.decorators import login_required

user_bp = Blueprint("user", __name__, url_prefix="/")


# ---------------------------------------------------------------------------
# Home / Search
# ---------------------------------------------------------------------------

@user_bp.get("/")
def home():
    stations = AdminService.get_all_stations()
    return render_template("user/home.html", stations=stations)


@user_bp.route("/search", methods=["GET", "POST"])
def search():
    stations = AdminService.get_all_stations()
    results = []
    searched = False
    # Support both GET (from home form) and POST
    if request.method == "POST":
        source_id = request.form.get("source_station_id", "").strip()
        dest_id = request.form.get("dest_station_id", "").strip()
        travel_date = request.form.get("travel_date", "").strip()
    else:
        source_id = request.args.get("source_station_id", "").strip()
        dest_id = request.args.get("dest_station_id", "").strip()
        travel_date = request.args.get("travel_date", "").strip()

    if source_id and dest_id and travel_date:
        results = AvailabilityEngine.search_trains(
            int(source_id), int(dest_id), travel_date
        )
        searched = True
    return render_template(
        "user/search_results.html",
        stations=stations,
        results=results,
        searched=searched,
    )


@user_bp.get("/api/trains/search")
def api_search():
    """JSON endpoint for AJAX train search."""
    source_id = request.args.get("source_station_id", "").strip()
    dest_id = request.args.get("dest_station_id", "").strip()
    travel_date = request.args.get("travel_date", "").strip()

    if not (source_id and dest_id and travel_date):
        return jsonify({"error": "Missing parameters"}), 400

    results = AvailabilityEngine.search_trains(
        int(source_id), int(dest_id), travel_date
    )
    # Convert Decimal/date/time to JSON-serialisable types
    serialisable = []
    for r in results:
        row = {}
        for k, v in r.items():
            row[k] = str(v) if not isinstance(v, (int, float, str, bool, type(None))) else v
        serialisable.append(row)
    return jsonify(serialisable)


# ---------------------------------------------------------------------------
# Seat map
# ---------------------------------------------------------------------------

@user_bp.get("/trains/<int:schedule_id>/seats")
def seat_map(schedule_id: int):
    class_id = request.args.get("class_id", type=int)
    if not class_id:
        abort(400)
    seats = AvailabilityEngine.get_seat_map(schedule_id, class_id)
    return render_template(
        "user/seat_map.html",
        seats=seats,
        schedule_id=schedule_id,
        class_id=class_id,
    )


@user_bp.get("/api/seats/<int:schedule_id>/<int:class_id>")
def api_seat_map(schedule_id: int, class_id: int):
    """JSON seat map for AJAX."""
    seats = AvailabilityEngine.get_seat_map(schedule_id, class_id)
    return jsonify(seats)


# ---------------------------------------------------------------------------
# Booking
# ---------------------------------------------------------------------------

@user_bp.get("/book/<int:schedule_id>/<int:class_id>")
@login_required
def booking_form(schedule_id: int, class_id: int):
    # Fetch schedule + class info for display
    info = db.session.execute(
        text(
            """
            SELECT t.train_number, t.train_name,
                   s.departure_date, s.departure_time,
                   cc.class_name, cc.total_seats
            FROM schedules s
            JOIN trains t ON t.train_id = s.train_id
            JOIN coach_classes cc ON cc.class_id = :class_id
            WHERE s.schedule_id = :schedule_id
            """
        ),
        {"schedule_id": schedule_id, "class_id": class_id},
    ).mappings().fetchone()

    seats = AvailabilityEngine.get_seat_map(schedule_id, class_id)
    available_seats = [s for s in seats if s["seat_status"] == "Available"]

    return render_template(
        "user/booking_form.html",
        info=dict(info) if info else {},
        available_seats=available_seats,
        schedule_id=schedule_id,
        class_id=class_id,
    )


@user_bp.post("/book")
@login_required
def confirm_booking():
    schedule_id = request.form.get("schedule_id", type=int)
    class_id = request.form.get("class_id", type=int)
    source_stop_id = request.form.get("source_stop_id", type=int)
    dest_stop_id = request.form.get("dest_stop_id", type=int)
    seat_ids = request.form.getlist("seat_ids", type=int)

    # Build passengers list from form
    names = request.form.getlist("passenger_name")
    ages = request.form.getlist("passenger_age", type=int)
    genders = request.form.getlist("passenger_gender")
    passengers = [
        {"passenger_name": n, "age": a, "gender": g}
        for n, a, g in zip(names, ages, genders)
    ]

    if not (schedule_id and class_id and source_stop_id and dest_stop_id and passengers):
        missing = []
        if not schedule_id: missing.append("schedule_id")
        if not class_id: missing.append("class_id")
        if not source_stop_id: missing.append("source_stop_id")
        if not dest_stop_id: missing.append("dest_stop_id")
        if not passengers: missing.append(f"passengers (names:{len(names)} ages:{len(ages)} gen:{len(genders)})")
        flash(f"Missing booking details: {', '.join(missing)}. Please try again.", "danger")
        return redirect(url_for("user.home"))

    try:
        result = BookingService.create_booking(
            user_id=session["user_id"],
            schedule_id=schedule_id,
            class_id=class_id,
            source_stop_id=source_stop_id,
            dest_stop_id=dest_stop_id,
            passengers=passengers,
            seat_ids=seat_ids,
        )
        flash(f"Booking {result['status']}! PNR: {result['pnr']}", "success")
        return redirect(url_for("user.booking_confirmation", pnr=result["pnr"]))
    except Exception as exc:
        flash(f"Booking failed: {exc}", "danger")
        return redirect(url_for("user.home"))


@user_bp.get("/booking/<pnr>")
@login_required
def booking_confirmation(pnr: str):
    booking = BookingService.get_booking_by_pnr(pnr)
    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for("user.home"))
    return render_template("user/booking_confirm.html", booking=booking)


# ---------------------------------------------------------------------------
# PNR Status
# ---------------------------------------------------------------------------

@user_bp.get("/pnr")
def pnr_status():
    return render_template("user/pnr_status.html", booking=None)


@user_bp.post("/pnr")
def pnr_lookup():
    pnr = request.form.get("pnr", "").strip().upper()
    booking = BookingService.get_booking_by_pnr(pnr) if pnr else None
    if pnr and not booking:
        flash(f"No booking found for PNR '{pnr}'.", "warning")
    return render_template("user/pnr_status.html", booking=booking)


# ---------------------------------------------------------------------------
# Dashboard / Booking History
# ---------------------------------------------------------------------------

@user_bp.get("/dashboard")
@login_required
def user_dashboard():
    history = BookingService.get_booking_history(session["user_id"])
    return render_template("user/dashboard.html", bookings=history)


# ---------------------------------------------------------------------------
# Cancellation
# ---------------------------------------------------------------------------

@user_bp.post("/cancel/<int:booking_id>")
@login_required
def cancel_booking(booking_id: int):
    user_id = session["user_id"]
    try:
        result = CancellationService.cancel_booking(booking_id, user_id)
        flash(
            f"Booking cancelled. Refund of ₹{result['refund_amount']} will be processed.",
            "success",
        )
    except ValueError as exc:
        flash(str(exc), "danger")
    except Exception as exc:
        flash(f"An unexpected error occurred: {exc}", "danger")
    return redirect(url_for("user.user_dashboard"))
