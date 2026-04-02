# Requirements Document

## Introduction

A Railway Reservation and Availability Engine built as a Flask web application backed by a MySQL database. The system allows passengers to search for trains, check seat availability, book tickets, and manage reservations. An admin panel allows railway staff to manage trains, routes, schedules, and view booking reports. The backend is intentionally SQL-heavy — all data operations use raw SQL queries (via SQLAlchemy's `text()` or direct cursor execution) to demonstrate SQL proficiency. The frontend is a clean, responsive UI built with Jinja2 templates, Bootstrap, and vanilla JavaScript.

---

## Glossary

- **System**: The Railway Reservation and Availability Engine web application
- **Passenger**: A registered user who searches for trains and books tickets
- **Admin**: A railway staff member who manages trains, routes, and schedules
- **Train**: A named rail service identified by a train number that runs on a defined route
- **Route**: An ordered sequence of stations a train passes through
- **Station**: A physical railway stop with a name and station code
- **Schedule**: A specific departure date and time for a train on its route
- **Seat**: A numbered position in a specific coach class on a train
- **Coach_Class**: A category of seating (e.g., Sleeper, AC 3-Tier, AC 2-Tier, First Class)
- **Booking**: A confirmed reservation linking a Passenger to one or more Seats on a Schedule
- **PNR**: Passenger Name Record — a unique alphanumeric identifier for a Booking
- **Availability_Engine**: The SQL-based subsystem that computes real-time seat availability
- **Waitlist**: A queue of Booking requests that are pending seat assignment
- **Fare**: The price charged per seat for a given Coach_Class and distance
- **Auth_Service**: The subsystem handling user registration, login, and session management

---

## Requirements

### Requirement 1: User Registration and Authentication

**User Story:** As a Passenger, I want to register and log in, so that I can book tickets and view my booking history.

#### Acceptance Criteria

1. THE Auth_Service SHALL allow a Passenger to register with a full name, email address, phone number, and password.
2. WHEN a Passenger submits a registration form, THE Auth_Service SHALL hash the password using bcrypt before storing it in the database.
3. WHEN a Passenger submits login credentials, THE Auth_Service SHALL verify the credentials against the stored hash using a raw SQL SELECT query.
4. IF a Passenger submits an email address that already exists in the database, THEN THE Auth_Service SHALL return a descriptive error message without creating a duplicate record.
5. WHEN a Passenger successfully logs in, THE Auth_Service SHALL create a server-side session and redirect the Passenger to the dashboard.
6. WHEN a Passenger logs out, THE Auth_Service SHALL invalidate the session and redirect to the login page.
7. THE Auth_Service SHALL enforce role-based access so that Admin routes are inaccessible to Passengers and unauthenticated users.

---

### Requirement 2: Station and Route Management (Admin)

**User Story:** As an Admin, I want to manage stations and routes, so that I can define the railway network.

#### Acceptance Criteria

1. THE System SHALL store each Station with a unique station code (e.g., "NDLS"), a full name, and a city.
2. THE System SHALL store each Route as an ordered list of Stations with a sequence number, distance from origin (in km), and scheduled arrival/departure offset (in minutes) for each stop.
3. WHEN an Admin creates a Route, THE System SHALL execute a raw SQL INSERT for the route and one INSERT per station stop in a single transaction.
4. WHEN an Admin updates a Route stop's distance or time offset, THE System SHALL execute a raw SQL UPDATE and reflect the change immediately.
5. IF an Admin attempts to delete a Station that is referenced by an existing Route, THEN THE System SHALL reject the deletion and return a descriptive error.

---

### Requirement 3: Train and Schedule Management (Admin)

**User Story:** As an Admin, I want to manage trains and their schedules, so that Passengers can search and book available services.

#### Acceptance Criteria

1. THE System SHALL store each Train with a train number, train name, assigned Route, and available Coach_Classes with total seat counts per class.
2. WHEN an Admin creates a Train, THE System SHALL execute raw SQL INSERTs to populate the trains table, coach_classes table, and seats table (one row per seat) within a single transaction.
3. WHEN an Admin creates a Schedule for a Train, THE System SHALL insert a schedule record with a departure date, departure time, and status (Active/Cancelled).
4. WHEN an Admin cancels a Schedule, THE System SHALL update the schedule status to Cancelled and update all associated Bookings to a Cancelled status using a raw SQL UPDATE with a JOIN or subquery.
5. THE System SHALL prevent duplicate Schedules for the same Train on the same departure date using a UNIQUE constraint enforced at the database level.

---

### Requirement 4: Train Search

**User Story:** As a Passenger, I want to search for trains between two stations on a given date, so that I can find available services.

#### Acceptance Criteria

1. WHEN a Passenger submits a search with a source station, destination station, and travel date, THE Availability_Engine SHALL execute a raw SQL query using JOINs across the routes, route_stops, trains, and schedules tables to return matching trains.
2. THE Availability_Engine SHALL include in each search result: train number, train name, departure time, arrival time, journey duration, and available seat count per Coach_Class.
3. THE Availability_Engine SHALL compute available seat count using a raw SQL subquery or aggregate that subtracts confirmed bookings from total seats.
4. IF no trains are found for the given search criteria, THEN THE System SHALL display a "No trains available" message on the search results page.
5. WHEN search results are returned, THE System SHALL display them sorted by departure time in ascending order, enforced via an ORDER BY clause in the SQL query.

---

### Requirement 5: Seat Availability Engine

**User Story:** As a Passenger, I want to see real-time seat availability before booking, so that I can choose the right train and class.

#### Acceptance Criteria

1. WHEN a Passenger selects a train and Coach_Class, THE Availability_Engine SHALL execute a raw SQL query to retrieve all seats for that coach class on that schedule, with each seat's status (Available, Booked, Waitlisted).
2. THE Availability_Engine SHALL determine seat status using a LEFT JOIN between the seats table and the booking_seats table filtered by schedule_id, so that unbooked seats appear as Available.
3. THE System SHALL display a visual seat map on the UI showing available and occupied seats using color coding.
4. WHEN two Passengers attempt to book the same seat simultaneously, THE System SHALL use a SQL transaction with a SELECT ... FOR UPDATE lock to prevent double-booking.
5. THE Availability_Engine SHALL support a waitlist: IF all seats in a Coach_Class are booked, THEN THE System SHALL offer the Passenger a Waitlist booking option.

---

### Requirement 6: Ticket Booking

**User Story:** As a Passenger, I want to book a ticket for a selected train, so that I have a confirmed seat reservation.

#### Acceptance Criteria

1. WHEN a Passenger confirms a booking, THE System SHALL execute a raw SQL INSERT into the bookings table and one INSERT per passenger into the booking_passengers table within a single transaction.
2. THE System SHALL generate a unique PNR for each Booking using a SQL function or application-level UUID, stored in the bookings table.
3. THE System SHALL compute the total fare using a raw SQL query that multiplies the per-km fare for the selected Coach_Class by the distance between the source and destination stations retrieved from the route_stops table.
4. WHEN a booking transaction commits successfully, THE System SHALL update the seat status by inserting a record into the booking_seats table linking the Booking to the assigned Seat.
5. IF a booking transaction fails for any reason, THEN THE System SHALL roll back all inserts and display a descriptive error message to the Passenger.
6. WHEN a booking is confirmed, THE System SHALL display the PNR, train details, seat details, and total fare on a booking confirmation page.

---

### Requirement 7: PNR Status and Booking History

**User Story:** As a Passenger, I want to check my PNR status and view past bookings, so that I can track my reservations.

#### Acceptance Criteria

1. WHEN a Passenger enters a PNR on the PNR status page, THE System SHALL execute a raw SQL SELECT with JOINs across bookings, booking_passengers, booking_seats, seats, schedules, trains, and route_stops tables to retrieve full booking details.
2. THE System SHALL display PNR status, passenger names, seat numbers, coach class, source station, destination station, departure date, and fare on the PNR status page.
3. WHEN a logged-in Passenger navigates to the booking history page, THE System SHALL execute a raw SQL SELECT filtered by the Passenger's user_id to return all past and upcoming bookings.
4. THE System SHALL display booking history sorted by booking date in descending order, enforced via an ORDER BY clause in the SQL query.

---

### Requirement 8: Ticket Cancellation

**User Story:** As a Passenger, I want to cancel a booking, so that I can get a refund and free up the seat for others.

#### Acceptance Criteria

1. WHEN a Passenger requests cancellation of a Booking, THE System SHALL update the booking status to Cancelled and delete or nullify the associated booking_seats records using a raw SQL UPDATE and DELETE within a single transaction.
2. THE System SHALL compute the refund amount based on a cancellation policy: cancellations more than 24 hours before departure receive a 90% refund; cancellations within 24 hours receive a 50% refund, computed using a MySQL `CASE` expression with MySQL's `DATEDIFF()` function.
3. WHEN a confirmed Booking is cancelled, THE System SHALL check the Waitlist for that schedule and Coach_Class using a raw SQL SELECT ORDER BY waitlist_position, and automatically promote the first Waitlisted Booking to Confirmed status.
4. IF a Passenger attempts to cancel a Booking after the train's departure time, THEN THE System SHALL reject the cancellation and display a descriptive error message.

---

### Requirement 9: Admin Dashboard and Reports

**User Story:** As an Admin, I want a dashboard with booking statistics and reports, so that I can monitor system usage.

#### Acceptance Criteria

1. WHEN an Admin loads the dashboard, THE System SHALL execute raw SQL aggregate queries (COUNT, SUM, GROUP BY) to display: total bookings today, total revenue today, total active trains, and total registered passengers.
2. THE System SHALL provide a booking report page where an Admin can filter bookings by train, date range, and Coach_Class, implemented using a dynamically constructed raw SQL SELECT with WHERE clauses.
3. THE System SHALL provide an occupancy report showing seat occupancy percentage per train per schedule, computed using a raw SQL query with a ratio of booked seats to total seats.
4. WHEN an Admin views the occupancy report, THE System SHALL display results sorted by occupancy percentage in descending order, enforced via an ORDER BY clause.
5. THE System SHALL provide a revenue report grouped by Coach_Class and date range, computed using a raw SQL GROUP BY query with SUM on the fare column.

---

### Requirement 10: Frontend UI

**User Story:** As a Passenger or Admin, I want a clean and responsive UI, so that I can use the system comfortably on any device.

#### Acceptance Criteria

1. THE System SHALL render all pages using Jinja2 templates that extend a base layout template providing a consistent navigation bar, header, and footer.
2. THE System SHALL use Bootstrap 5 for responsive grid layout so that all pages are usable on desktop, tablet, and mobile screen sizes.
3. THE System SHALL display flash messages for all success and error events (e.g., booking confirmed, login failed) using Bootstrap alert components.
4. WHEN a Passenger performs a train search, THE System SHALL display a loading indicator while the SQL query executes and render results without a full page reload using a fetch API call to a JSON endpoint.
5. THE System SHALL use a color-coded seat map rendered in HTML/CSS where available seats are displayed in green and booked seats are displayed in red.
6. THE System SHALL provide a print-friendly booking confirmation page that a Passenger can use as a ticket.

---

### Requirement 11: MySQL Database Schema and Raw SQL Standards

**User Story:** As a developer, I want all data access to use raw SQL against a MySQL database, so that the project demonstrates SQL proficiency with MySQL specifically.

#### Acceptance Criteria

1. THE System SHALL use MySQL (version 8.0 or later) as the sole database engine, connected via the `PyMySQL` or `mysql-connector-python` driver configured in the Flask application's `SQLALCHEMY_DATABASE_URI`.
2. THE System SHALL define the complete database schema as raw MySQL DDL statements stored in `app/db/sql/schema.sql`, including all tables, primary keys, foreign keys, indexes, and MySQL-specific constraints (e.g., `UNIQUE`, `ENGINE=InnoDB`, `DEFAULT CHARSET=utf8mb4`).
3. THE System SHALL execute all SELECT, INSERT, UPDATE, and DELETE operations using SQLAlchemy's `text()` function with named bind parameters (`:param_name` syntax) to prevent SQL injection against the MySQL backend.
4. THE System SHALL store all complex queries (availability computation, fare calculation, waitlist promotion) as `.sql` files in `app/db/sql/` and load them at runtime.
5. THE System SHALL use MySQL transactions (`START TRANSACTION` / `COMMIT` / `ROLLBACK`) explicitly for all multi-step write operations such as booking creation and cancellation.
6. THE System SHALL use MySQL's `DATEDIFF()` function for all date difference calculations, including the cancellation refund policy computation in Requirement 8.
7. THE System SHALL use MySQL's `SELECT ... FOR UPDATE` row-level locking within a transaction for concurrent seat booking to prevent double-booking, as referenced in Requirement 5.
8. THE System SHALL seed the database with realistic sample data using raw MySQL INSERT statements stored in `app/db/seeders/seed.sql`, including at least 10 stations, 5 routes, 8 trains, and 100 sample bookings.
