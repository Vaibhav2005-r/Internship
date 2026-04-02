# Design Document: Railway Reservation and Availability Engine

## Overview

The Railway Reservation and Availability Engine is a Flask web application backed by MySQL 8.0+. It serves two user roles — Passengers and Admins — through a Jinja2/Bootstrap 5 frontend. All data access is intentionally raw-SQL-heavy, using SQLAlchemy's `text()` with named bind parameters. The system's core value is the Availability Engine: a set of SQL queries that compute real-time seat availability, handle concurrent booking with row-level locking, manage waitlists, and calculate fares from route distance data.

### Design Goals

- Demonstrate SQL proficiency: every read/write goes through raw SQL via `text()`
- Correctness under concurrency: `SELECT ... FOR UPDATE` prevents double-booking
- Clean separation: routes → services → raw SQL queries loaded from `.sql` files
- Responsive UI: Bootstrap 5 + Jinja2 templates with a dynamic seat map via fetch API

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Browser (Client)                     │
│         Bootstrap 5 + Vanilla JS (fetch API)            │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP
┌────────────────────────▼────────────────────────────────┐
│                  Flask Application                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐  │
│  │auth_bp   │  │user_bp   │  │admin_bp              │  │
│  │/auth/*   │  │/user/*   │  │/admin/*              │  │
│  └────┬─────┘  └────┬─────┘  └──────────┬───────────┘  │
│       │             │                    │              │
│  ┌────▼─────────────▼────────────────────▼───────────┐  │
│  │              Service Layer                        │  │
│  │  AuthService  BookingService  AvailabilityEngine  │  │
│  │  AdminService  ReportService  CancellationService │  │
│  └────────────────────────┬──────────────────────────┘  │
│                           │ SQLAlchemy text()            │
│  ┌────────────────────────▼──────────────────────────┐  │
│  │           SQL Query Files (app/db/sql/)           │  │
│  │  availability.sql  booking.sql  reports.sql ...   │  │
│  └────────────────────────┬──────────────────────────┘  │
└───────────────────────────┼─────────────────────────────┘
                            │ PyMySQL driver
┌───────────────────────────▼─────────────────────────────┐
│                  MySQL 8.0+ Database                     │
│              (railway_engine schema)                     │
└─────────────────────────────────────────────────────────┘
```

### Request Flow

1. Browser sends HTTP request to a Flask Blueprint route
2. Route handler validates input, checks session/role, calls a Service
3. Service loads the relevant `.sql` file (or inline `text()`), binds parameters, executes via `db.session`
4. Service returns a result dict/list to the route handler
5. Route handler renders a Jinja2 template (or returns JSON for fetch endpoints)
6. Template extends `base.html`, injects data, renders Bootstrap components

---

## Components and Interfaces

### Flask Blueprints

| Blueprint | Prefix | Responsibility |
|-----------|--------|----------------|
| `auth_bp` | `/auth` | Register, login, logout |
| `user_bp` | `/` | Search, booking, PNR, history, cancellation |
| `admin_bp` | `/admin` | Train/route/schedule CRUD, dashboard, reports |

### Service Layer

| Service | File | Responsibility |
|---------|------|----------------|
| `AuthService` | `services/auth_service.py` | Password hashing, credential verification, session management |
| `AvailabilityEngine` | `services/availability_engine.py` | Seat availability queries, seat map generation |
| `BookingService` | `services/booking_service.py` | PNR generation, booking transaction, fare calculation |
| `CancellationService` | `services/cancellation_service.py` | Cancellation, refund calculation, waitlist promotion |
| `AdminService` | `services/admin_service.py` | Station/route/train/schedule CRUD |
| `ReportService` | `services/report_service.py` | Dashboard aggregates, booking/occupancy/revenue reports |

### Utility Modules

| Module | File | Responsibility |
|--------|------|----------------|
| `sql_loader` | `utils/sql_loader.py` | Load `.sql` files from `app/db/sql/` at runtime |
| `decorators` | `utils/decorators.py` | `@login_required`, `@admin_required` route decorators |
| `pnr_generator` | `utils/pnr_generator.py` | Generate unique alphanumeric PNR strings |

---

## Data Models

### MySQL Schema (ERD Summary)

```
users ──< bookings >── schedules ──< trains >── routes
                          │                        │
                    booking_seats            route_stops
                          │                        │
                        seats                  stations
                          │
                    coach_classes
```

### Table Definitions

#### `users`
```sql
CREATE TABLE users (
    user_id      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    full_name    VARCHAR(120)        NOT NULL,
    email        VARCHAR(255)        NOT NULL,
    phone        VARCHAR(15)         NOT NULL,
    password_hash VARCHAR(255)       NOT NULL,
    role         ENUM('passenger','admin') NOT NULL DEFAULT 'passenger',
    created_at   DATETIME            NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `stations`
```sql
CREATE TABLE stations (
    station_id   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    station_code VARCHAR(10)  NOT NULL,
    station_name VARCHAR(120) NOT NULL,
    city         VARCHAR(80)  NOT NULL,
    UNIQUE KEY uq_stations_code (station_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `routes`
```sql
CREATE TABLE routes (
    route_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    route_name   VARCHAR(120) NOT NULL,
    origin_station_id   INT UNSIGNED NOT NULL,
    terminal_station_id INT UNSIGNED NOT NULL,
    CONSTRAINT fk_routes_origin    FOREIGN KEY (origin_station_id)   REFERENCES stations(station_id),
    CONSTRAINT fk_routes_terminal  FOREIGN KEY (terminal_station_id) REFERENCES stations(station_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `route_stops`
```sql
CREATE TABLE route_stops (
    stop_id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    route_id         INT UNSIGNED NOT NULL,
    station_id       INT UNSIGNED NOT NULL,
    stop_sequence    SMALLINT UNSIGNED NOT NULL,
    distance_from_origin_km DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    arrival_offset_min   INT NOT NULL DEFAULT 0,
    departure_offset_min INT NOT NULL DEFAULT 0,
    CONSTRAINT fk_rs_route   FOREIGN KEY (route_id)   REFERENCES routes(route_id),
    CONSTRAINT fk_rs_station FOREIGN KEY (station_id) REFERENCES stations(station_id),
    UNIQUE KEY uq_rs_route_seq (route_id, stop_sequence)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `trains`
```sql
CREATE TABLE trains (
    train_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    train_number VARCHAR(10)  NOT NULL,
    train_name   VARCHAR(120) NOT NULL,
    route_id     INT UNSIGNED NOT NULL,
    CONSTRAINT fk_trains_route FOREIGN KEY (route_id) REFERENCES routes(route_id),
    UNIQUE KEY uq_trains_number (train_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `coach_classes`
```sql
CREATE TABLE coach_classes (
    class_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    train_id     INT UNSIGNED NOT NULL,
    class_name   ENUM('Sleeper','AC_3Tier','AC_2Tier','First_Class') NOT NULL,
    total_seats  SMALLINT UNSIGNED NOT NULL,
    fare_per_km  DECIMAL(6,4) NOT NULL,
    CONSTRAINT fk_cc_train FOREIGN KEY (train_id) REFERENCES trains(train_id),
    UNIQUE KEY uq_cc_train_class (train_id, class_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `seats`
```sql
CREATE TABLE seats (
    seat_id      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    class_id     INT UNSIGNED NOT NULL,
    seat_number  VARCHAR(10)  NOT NULL,
    CONSTRAINT fk_seats_class FOREIGN KEY (class_id) REFERENCES coach_classes(class_id),
    UNIQUE KEY uq_seats_class_num (class_id, seat_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `schedules`
```sql
CREATE TABLE schedules (
    schedule_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    train_id       INT UNSIGNED NOT NULL,
    departure_date DATE         NOT NULL,
    departure_time TIME         NOT NULL,
    status         ENUM('Active','Cancelled') NOT NULL DEFAULT 'Active',
    CONSTRAINT fk_sched_train FOREIGN KEY (train_id) REFERENCES trains(train_id),
    UNIQUE KEY uq_sched_train_date (train_id, departure_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `bookings`
```sql
CREATE TABLE bookings (
    booking_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    pnr            VARCHAR(10)  NOT NULL,
    user_id        INT UNSIGNED NOT NULL,
    schedule_id    INT UNSIGNED NOT NULL,
    class_id       INT UNSIGNED NOT NULL,
    source_stop_id INT UNSIGNED NOT NULL,
    dest_stop_id   INT UNSIGNED NOT NULL,
    total_fare     DECIMAL(10,2) NOT NULL,
    status         ENUM('Confirmed','Waitlisted','Cancelled') NOT NULL DEFAULT 'Confirmed',
    waitlist_position SMALLINT UNSIGNED NULL,
    booked_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_bk_user     FOREIGN KEY (user_id)     REFERENCES users(user_id),
    CONSTRAINT fk_bk_schedule FOREIGN KEY (schedule_id) REFERENCES schedules(schedule_id),
    CONSTRAINT fk_bk_class    FOREIGN KEY (class_id)    REFERENCES coach_classes(class_id),
    CONSTRAINT fk_bk_src_stop FOREIGN KEY (source_stop_id) REFERENCES route_stops(stop_id),
    CONSTRAINT fk_bk_dst_stop FOREIGN KEY (dest_stop_id)   REFERENCES route_stops(stop_id),
    UNIQUE KEY uq_bookings_pnr (pnr),
    INDEX idx_bk_user (user_id),
    INDEX idx_bk_schedule (schedule_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `booking_passengers`
```sql
CREATE TABLE booking_passengers (
    bp_id        INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    booking_id   INT UNSIGNED NOT NULL,
    passenger_name VARCHAR(120) NOT NULL,
    age          TINYINT UNSIGNED NOT NULL,
    gender       ENUM('M','F','Other') NOT NULL,
    CONSTRAINT fk_bp_booking FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

#### `booking_seats`
```sql
CREATE TABLE booking_seats (
    bs_id        INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    booking_id   INT UNSIGNED NOT NULL,
    seat_id      INT UNSIGNED NOT NULL,
    CONSTRAINT fk_bs_booking FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE,
    CONSTRAINT fk_bs_seat    FOREIGN KEY (seat_id)    REFERENCES seats(seat_id),
    UNIQUE KEY uq_bs_seat_booking (seat_id, booking_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### Key Indexes

| Table | Index | Purpose |
|-------|-------|---------|
| `bookings` | `idx_bk_schedule` | Fast availability lookups by schedule |
| `bookings` | `idx_bk_user` | Fast booking history by user |
| `route_stops` | `uq_rs_route_seq` | Enforce stop ordering, fast route traversal |
| `schedules` | `uq_sched_train_date` | Prevent duplicate schedules |
| `booking_seats` | `uq_bs_seat_booking` | Prevent double-booking at DB level |

---

## Key SQL Query Design

### Availability Engine Queries

**Train Search** (`app/db/sql/search_trains.sql`):
Joins `route_stops` twice (source stop and destination stop) to find trains where the source stop sequence is less than the destination stop sequence on the same route, then joins `schedules` filtered by departure date and status = 'Active'. A subquery counts confirmed bookings per class to compute available seats.

```sql
SELECT
    t.train_id, t.train_number, t.train_name,
    src.departure_offset_min AS src_dep_offset,
    dst.arrival_offset_min   AS dst_arr_offset,
    TIMEDIFF(
        ADDTIME(s.departure_time, SEC_TO_TIME(dst.arrival_offset_min * 60)),
        ADDTIME(s.departure_time, SEC_TO_TIME(src.departure_offset_min * 60))
    ) AS journey_duration,
    s.departure_date, s.departure_time, s.schedule_id,
    cc.class_id, cc.class_name,
    cc.total_seats - COALESCE(booked.cnt, 0) AS available_seats
FROM trains t
JOIN routes r         ON t.route_id = r.route_id
JOIN route_stops src  ON src.route_id = r.route_id AND src.station_id = :source_station_id
JOIN route_stops dst  ON dst.route_id = r.route_id AND dst.station_id = :dest_station_id
JOIN schedules s      ON s.train_id = t.train_id
                      AND s.departure_date = :travel_date
                      AND s.status = 'Active'
JOIN coach_classes cc ON cc.train_id = t.train_id
LEFT JOIN (
    SELECT schedule_id, class_id, COUNT(*) AS cnt
    FROM bookings
    WHERE status = 'Confirmed'
    GROUP BY schedule_id, class_id
) booked ON booked.schedule_id = s.schedule_id AND booked.class_id = cc.class_id
WHERE src.stop_sequence < dst.stop_sequence
ORDER BY s.departure_time ASC;
```

**Seat Map Query** (`app/db/sql/seat_map.sql`):
Left-joins `seats` with `booking_seats` filtered by `schedule_id` to determine per-seat status.

```sql
SELECT
    se.seat_id, se.seat_number,
    CASE
        WHEN bs.bs_id IS NOT NULL AND b.status = 'Confirmed'   THEN 'Booked'
        WHEN bs.bs_id IS NOT NULL AND b.status = 'Waitlisted'  THEN 'Waitlisted'
        ELSE 'Available'
    END AS seat_status
FROM seats se
LEFT JOIN booking_seats bs ON bs.seat_id = se.seat_id
LEFT JOIN bookings b       ON b.booking_id = bs.booking_id
                           AND b.schedule_id = :schedule_id
                           AND b.status IN ('Confirmed','Waitlisted')
WHERE se.class_id = :class_id
ORDER BY se.seat_number;
```

**Fare Calculation** (`app/db/sql/calculate_fare.sql`):
Computes distance between source and destination stops, multiplies by `fare_per_km`.

```sql
SELECT
    (dst.distance_from_origin_km - src.distance_from_origin_km) * cc.fare_per_km AS total_fare
FROM route_stops src
JOIN route_stops dst ON dst.stop_id = :dest_stop_id
JOIN coach_classes cc ON cc.class_id = :class_id
WHERE src.stop_id = :source_stop_id;
```

### Booking Transaction (application-level)

```
BEGIN TRANSACTION
  1. SELECT ... FOR UPDATE on target seats (lock rows)
  2. Re-check availability (seats not in confirmed bookings for this schedule)
  3. INSERT INTO bookings (pnr, user_id, schedule_id, class_id, ...)
  4. INSERT INTO booking_passengers (booking_id, ...) for each passenger
  5. INSERT INTO booking_seats (booking_id, seat_id) for each seat
COMMIT  -- or ROLLBACK on any failure
```

### Cancellation Transaction (`app/db/sql/cancel_booking.sql`)

```
BEGIN TRANSACTION
  1. Verify booking belongs to user and departure has not passed
  2. Compute refund using CASE/DATEDIFF:
     CASE WHEN DATEDIFF(s.departure_date, CURDATE()) > 0
               AND TIMEDIFF(s.departure_time, CURTIME()) > '24:00:00'
          THEN b.total_fare * 0.90
          ELSE b.total_fare * 0.50
     END AS refund_amount
  3. UPDATE bookings SET status = 'Cancelled' WHERE booking_id = :booking_id
  4. DELETE FROM booking_seats WHERE booking_id = :booking_id
  5. SELECT first waitlisted booking for same schedule+class ORDER BY waitlist_position
  6. If found: UPDATE bookings SET status='Confirmed', waitlist_position=NULL
               INSERT INTO booking_seats for promoted booking's seats
COMMIT
```

### Admin Report Queries

**Dashboard aggregates** (`app/db/sql/dashboard_stats.sql`):
```sql
SELECT
    (SELECT COUNT(*) FROM bookings WHERE DATE(booked_at) = CURDATE() AND status='Confirmed') AS bookings_today,
    (SELECT COALESCE(SUM(total_fare),0) FROM bookings WHERE DATE(booked_at) = CURDATE() AND status='Confirmed') AS revenue_today,
    (SELECT COUNT(*) FROM trains) AS total_trains,
    (SELECT COUNT(*) FROM users WHERE role='passenger') AS total_passengers;
```

**Occupancy report** (`app/db/sql/occupancy_report.sql`):
```sql
SELECT
    t.train_number, t.train_name, s.departure_date,
    cc.class_name,
    cc.total_seats,
    COUNT(b.booking_id) AS booked_seats,
    ROUND(COUNT(b.booking_id) / cc.total_seats * 100, 1) AS occupancy_pct
FROM schedules s
JOIN trains t       ON t.train_id = s.train_id
JOIN coach_classes cc ON cc.train_id = t.train_id
LEFT JOIN bookings b  ON b.schedule_id = s.schedule_id
                      AND b.class_id = cc.class_id
                      AND b.status = 'Confirmed'
GROUP BY t.train_id, s.schedule_id, cc.class_id
ORDER BY occupancy_pct DESC;
```

---

## Route and API Design

### Auth Routes (`/auth`)

| Method | Path | Handler | Description |
|--------|------|---------|-------------|
| GET | `/auth/login` | `login_page` | Render login form |
| POST | `/auth/login` | `login_submit` | Verify credentials, create session |
| GET | `/auth/register` | `register_page` | Render registration form |
| POST | `/auth/register` | `register_submit` | Create user, hash password |
| POST | `/auth/logout` | `logout` | Invalidate session, redirect |

### User Routes (`/`)

| Method | Path | Handler | Description |
|--------|------|---------|-------------|
| GET | `/` | `home` | Landing page with search form |
| GET/POST | `/search` | `search_trains` | Train search form + results |
| GET | `/api/trains/search` | `api_search` | JSON endpoint for fetch API |
| GET | `/trains/<schedule_id>/seats` | `seat_map` | Seat availability map |
| GET | `/api/seats/<schedule_id>/<class_id>` | `api_seat_map` | JSON seat map for fetch |
| GET | `/book/<schedule_id>/<class_id>` | `booking_form` | Booking form |
| POST | `/book` | `confirm_booking` | Execute booking transaction |
| GET | `/booking/<pnr>` | `booking_confirmation` | Confirmation page |
| GET | `/pnr` | `pnr_status_page` | PNR lookup form |
| POST | `/pnr` | `pnr_status_result` | PNR status result |
| GET | `/dashboard` | `user_dashboard` | Booking history |
| POST | `/cancel/<booking_id>` | `cancel_booking` | Cancel booking |

### Admin Routes (`/admin`)

| Method | Path | Handler | Description |
|--------|------|---------|-------------|
| GET | `/admin/dashboard` | `dashboard` | Stats overview |
| GET/POST | `/admin/stations` | `manage_stations` | List + add stations |
| DELETE | `/admin/stations/<id>` | `delete_station` | Delete station |
| GET/POST | `/admin/routes` | `manage_routes` | List + add routes |
| GET/POST | `/admin/routes/<id>/stops` | `manage_stops` | Edit route stops |
| GET/POST | `/admin/trains` | `manage_trains` | List + add trains |
| GET/POST | `/admin/schedules` | `manage_schedules` | List + add schedules |
| POST | `/admin/schedules/<id>/cancel` | `cancel_schedule` | Cancel schedule + bookings |
| GET | `/admin/reports/bookings` | `booking_report` | Filtered booking report |
| GET | `/admin/reports/occupancy` | `occupancy_report` | Occupancy report |
| GET | `/admin/reports/revenue` | `revenue_report` | Revenue by class/date |

---

## Frontend Design

### Template Hierarchy

```
templates/
├── layouts/
│   └── base.html          # Bootstrap 5 navbar, flash messages, footer
├── auth/
│   ├── login.html
│   └── register.html
├── user/
│   ├── home.html          # Search form
│   ├── search_results.html
│   ├── seat_map.html      # Color-coded seat grid
│   ├── booking_form.html  # Passenger details form
│   ├── booking_confirm.html  # PNR + print-friendly section
│   ├── pnr_status.html
│   └── dashboard.html     # Booking history table
└── admin/
    ├── dashboard.html     # Stats cards
    ├── stations.html
    ├── routes.html
    ├── trains.html
    ├── schedules.html
    └── reports/
        ├── bookings.html
        ├── occupancy.html
        └── revenue.html
```

### Key UI Components

**Seat Map** (`seat_map.html`):
- Fetched via `GET /api/seats/<schedule_id>/<class_id>` returning JSON
- Rendered as a CSS grid of seat buttons
- Green (`btn-success`) = Available, Red (`btn-danger`) = Booked, Yellow (`btn-warning`) = Waitlisted
- Clicking an available seat toggles selection; selected seats passed to booking form as hidden inputs

**Search Results** (`search_results.html`):
- Triggered by `fetch('/api/trains/search?...')` on form submit
- Shows loading spinner while awaiting response
- Results rendered client-side from JSON, each row has a "Book" button

**Booking Confirmation** (`booking_confirm.html`):
- Contains a `@media print` CSS section that hides nav/footer
- Displays PNR, train details, passenger list, seat numbers, fare breakdown

**Flash Messages** (`base.html`):
```html
{% for category, message in get_flashed_messages(with_categories=true) %}
<div class="alert alert-{{ 'danger' if category == 'error' else category }} alert-dismissible fade show">
  {{ message }}
  <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
</div>
{% endfor %}
```

### Static Assets

```
static/
├── css/
│   └── style.css       # Custom overrides, seat map grid, print styles
└── js/
    ├── search.js       # fetch-based train search with loading indicator
    └── seat_map.js     # Seat selection logic, form submission
```

---

## Data Flow Diagrams

### Booking Flow

```
Passenger                Flask (user_bp)         BookingService          MySQL
    │                         │                        │                    │
    │── GET /book/... ────────►│                        │                    │
    │◄─ booking_form.html ─────│                        │                    │
    │                         │                        │                    │
    │── POST /book ───────────►│                        │                    │
    │                         │── confirm_booking() ──►│                    │
    │                         │                        │── BEGIN TX ───────►│
    │                         │                        │── SELECT FOR UPDATE►│
    │                         │                        │◄─ locked seats ─────│
    │                         │                        │── INSERT bookings ─►│
    │                         │                        │── INSERT bp ───────►│
    │                         │                        │── INSERT bs ───────►│
    │                         │                        │── COMMIT ──────────►│
    │                         │◄─ booking result ──────│                    │
    │◄─ redirect /booking/PNR ─│                        │                    │
```

### Cancellation + Waitlist Promotion Flow

```
Passenger                Flask                CancellationService        MySQL
    │                      │                         │                      │
    │── POST /cancel/id ──►│                         │                      │
    │                      │── cancel_booking() ────►│                      │
    │                      │                         │── BEGIN TX ─────────►│
    │                      │                         │── check departure ──►│
    │                      │                         │── CASE/DATEDIFF ────►│
    │                      │                         │◄─ refund_amount ──────│
    │                      │                         │── UPDATE cancelled ─►│
    │                      │                         │── DELETE bs ────────►│
    │                      │                         │── SELECT waitlist ──►│
    │                      │                         │◄─ first waitlisted ───│
    │                      │                         │── UPDATE promoted ──►│
    │                      │                         │── INSERT bs ────────►│
    │                      │                         │── COMMIT ───────────►│
    │◄─ cancellation page ─│                         │                      │
```

---

## Error Handling

| Scenario | Handling |
|----------|----------|
| Duplicate email on register | Service catches `IntegrityError` on `uq_users_email`, flashes error |
| Duplicate schedule | Service catches `IntegrityError` on `uq_sched_train_date`, flashes error |
| Delete station with route reference | MySQL FK constraint raises error; service catches and flashes descriptive message |
| Booking transaction failure | `except Exception` triggers `db.session.rollback()`, flashes error, redirects |
| Double-booking attempt | `SELECT ... FOR UPDATE` + re-check inside TX; second transaction sees seat taken, raises error |
| Cancel after departure | Service checks `departure_date + departure_time < NOW()`, returns 400 with error message |
| No trains found | Service returns empty list; template renders "No trains available" alert |
| Unauthorized admin access | `@admin_required` decorator checks `session['role'] == 'admin'`, redirects to login with 403 |
| PNR not found | Service returns `None`; template renders "PNR not found" alert |

All unhandled exceptions are caught by a global `@app.errorhandler(500)` that renders a generic error page without leaking stack traces in production.

---

## Testing Strategy

### Dual Testing Approach

Both unit tests and property-based tests are required. Unit tests cover specific examples, integration points, and error conditions. Property-based tests verify universal correctness properties across randomized inputs.

### Unit Tests (`tests/`)

```
tests/
├── conftest.py              # Flask test client, in-memory SQLite fixture (schema parity)
├── test_auth.py             # Register, login, duplicate email, role enforcement
├── test_availability.py     # Search query results, seat map status
├── test_booking.py          # Booking transaction, PNR uniqueness, fare calculation
├── test_cancellation.py     # Refund calculation, waitlist promotion, post-departure rejection
├── test_admin.py            # Station/route/train CRUD, schedule cancellation cascade
└── test_reports.py          # Dashboard aggregates, occupancy/revenue report queries
```

Unit tests focus on:
- Specific examples demonstrating correct behavior (e.g., booking a specific seat returns the expected PNR)
- Integration points between service layer and SQL queries
- Error conditions (duplicate email, cancel after departure, FK violation on station delete)

### Property-Based Tests

Use **Hypothesis** (Python property-based testing library) with a minimum of 100 examples per property.

Each property test is tagged with a comment in the format:
`# Feature: railway-reservation-engine, Property N: <property_text>`

```
tests/
└── test_properties.py   # All property-based tests
```

### Property-Based Testing Configuration

```python
from hypothesis import given, settings
settings.register_profile("ci", max_examples=100)
settings.load_profile("ci")
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: Credential Round-Trip

*For any* valid registration input (name, email, phone, password), registering a user and then logging in with the same email and password should succeed, while logging in with any different password should fail.

**Validates: Requirements 1.2, 1.3**

---

### Property 2: No Duplicate Users

*For any* email address, attempting to register two users with the same email should result in exactly one user record in the database and an error on the second attempt.

**Validates: Requirements 1.4**

---

### Property 3: Session Invalidation on Logout

*For any* authenticated session, logging out should result in a session that no longer contains the user's identity (user_id and role), making all protected routes inaccessible.

**Validates: Requirements 1.6**

---

### Property 4: Role-Based Access Enforcement

*For any* admin route and any request carrying a passenger-role session (or no session), the response should be a redirect or 403 — never the admin page content.

**Validates: Requirements 1.7**

---

### Property 5: Station Code Uniqueness

*For any* two station creation attempts using the same station_code, the second attempt should fail and only one station record should exist with that code.

**Validates: Requirements 2.1**

---

### Property 6: Route Stop Sequence Invariant

*For any* route, the stop_sequence values across all route_stops for that route should be strictly increasing with no gaps or duplicates.

**Validates: Requirements 2.2**

---

### Property 7: Route Creation Atomicity

*For any* route creation attempt where one or more stop inserts fail, neither the route record nor any stop records should be committed to the database.

**Validates: Requirements 2.3**

---

### Property 8: Route Stop Update Round-Trip

*For any* route stop, updating its distance_from_origin_km or time offset and then reading it back should return the updated value.

**Validates: Requirements 2.4**

---

### Property 9: Station Deletion Rejection When Referenced

*For any* station that is referenced by at least one route_stop, a deletion attempt should be rejected and the station should still exist in the database afterward.

**Validates: Requirements 2.5**

---

### Property 10: Train Creation Atomicity and Seat Count Invariant

*For any* train creation, the total number of rows in the seats table for that train should equal the sum of total_seats across all coach_classes for that train, and if any part of the transaction fails, no records for that train should exist.

**Validates: Requirements 3.2**

---

### Property 11: Schedule Cancellation Cascades to All Bookings

*For any* schedule with N confirmed bookings, cancelling that schedule should result in all N associated bookings having status = 'Cancelled'.

**Validates: Requirements 3.4**

---

### Property 12: No Duplicate Schedules for Same Train and Date

*For any* train and departure date, attempting to create two schedules should fail on the second attempt, leaving exactly one schedule record for that train+date combination.

**Validates: Requirements 3.5**

---

### Property 13: Search Result Completeness and Availability Arithmetic

*For any* search query (source station, destination station, travel date) that matches at least one active schedule, every result should contain all required fields (train_number, train_name, departure_time, arrival_time, journey_duration, available_seats per class), and for each result, available_seats should equal total_seats minus the count of confirmed bookings for that schedule and class.

**Validates: Requirements 4.1, 4.2, 4.3**

---

### Property 14: Search Results Ordered by Departure Time

*For any* non-empty search result list, each result's departure_time should be less than or equal to the next result's departure_time (ascending order).

**Validates: Requirements 4.5**

---

### Property 15: Seat Map Completeness

*For any* schedule and coach class, the seat map query should return exactly total_seats rows, each with a seat_number and a status of 'Available', 'Booked', or 'Waitlisted', with no seat appearing more than once.

**Validates: Requirements 5.1**

---

### Property 16: No Double-Booking Under Concurrency

*For any* seat on any schedule, after two concurrent booking attempts for the same seat, exactly one should succeed (status = 'Confirmed') and the other should fail or be waitlisted — the seat should never appear in two confirmed bookings for the same schedule.

**Validates: Requirements 5.4**

---

### Property 17: Waitlist Offered When Class Is Full

*For any* schedule and coach class where all seats are confirmed-booked, a new booking attempt should result in a booking with status = 'Waitlisted' rather than an error or a double-booking.

**Validates: Requirements 5.5**

---

### Property 18: Booking Atomicity

*For any* booking submission, either all three inserts (bookings, booking_passengers, booking_seats) commit together, or none of them do — no partial booking state should exist in the database after a failure.

**Validates: Requirements 6.1, 6.4, 6.5**

---

### Property 19: PNR Uniqueness

*For any* two distinct bookings, their PNR values should be different.

**Validates: Requirements 6.2**

---

### Property 20: Fare Calculation Correctness

*For any* booking, total_fare should equal fare_per_km for the selected coach class multiplied by the distance between the destination stop and the source stop (dest.distance_from_origin_km - src.distance_from_origin_km).

**Validates: Requirements 6.3**

---

### Property 21: PNR Lookup Returns Complete Data

*For any* valid PNR, the lookup result should contain all required fields: PNR status, passenger names, seat numbers, coach class, source station, destination station, departure date, and fare.

**Validates: Requirements 7.1, 7.2**

---

### Property 22: Booking History Filtered by User

*For any* user, the booking history should contain exactly the bookings associated with that user's user_id and no bookings belonging to other users.

**Validates: Requirements 7.3**

---

### Property 23: Booking History Ordered by Date Descending

*For any* booking history result list, each record's booked_at should be greater than or equal to the next record's booked_at (descending order).

**Validates: Requirements 7.4**

---

### Property 24: Cancellation Atomicity and State Invariant

*For any* cancellation, after the transaction commits, the booking's status should be 'Cancelled' and the count of booking_seats records for that booking should be zero — both changes must occur together or neither should.

**Validates: Requirements 8.1**

---

### Property 25: Refund Calculation Correctness

*For any* booking cancellation, the refund amount should equal total_fare × 0.90 if the cancellation occurs more than 24 hours before departure, and total_fare × 0.50 if within 24 hours of departure.

**Validates: Requirements 8.2**

---

### Property 26: Waitlist Promotion on Cancellation

*For any* cancellation of a confirmed booking where at least one waitlisted booking exists for the same schedule and coach class, the waitlisted booking with the lowest waitlist_position should be promoted to 'Confirmed' status.

**Validates: Requirements 8.3**

---

### Property 27: Post-Departure Cancellation Rejection

*For any* booking where the schedule's departure_date and departure_time are in the past, a cancellation attempt should be rejected and the booking status should remain unchanged.

**Validates: Requirements 8.4**

---

### Property 28: Dashboard Stats Correctness

*For any* database state, the dashboard's bookings_today value should equal the COUNT of bookings with status='Confirmed' and DATE(booked_at) = CURDATE(), and revenue_today should equal the SUM of total_fare for those same bookings.

**Validates: Requirements 9.1**

---

### Property 29: Booking Report Filter Correctness

*For any* combination of filter parameters (train, date range, coach class), every booking returned by the report should satisfy all applied filter criteria, and no booking satisfying all criteria should be omitted.

**Validates: Requirements 9.2**

---

### Property 30: Occupancy Report Arithmetic and Ordering

*For any* schedule and coach class, the occupancy_pct in the report should equal (confirmed_booking_count / total_seats) × 100, and the result set should be ordered with the highest occupancy_pct first.

**Validates: Requirements 9.3, 9.4**

---

### Property 31: Revenue Report Arithmetic

*For any* date range and coach class filter, the revenue figure should equal the SUM of total_fare for all confirmed bookings matching those criteria.

**Validates: Requirements 9.5**

