-- =============================================================================
-- Railway Reservation and Availability Engine — MySQL Schema
-- =============================================================================
-- Re-runnable: DROP TABLE statements in reverse dependency order ensure a clean
-- slate before each CREATE TABLE run.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- Drop tables in reverse FK dependency order
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS booking_seats;
DROP TABLE IF EXISTS booking_passengers;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS schedules;
DROP TABLE IF EXISTS seats;
DROP TABLE IF EXISTS coach_classes;
DROP TABLE IF EXISTS trains;
DROP TABLE IF EXISTS route_stops;
DROP TABLE IF EXISTS routes;
DROP TABLE IF EXISTS stations;
DROP TABLE IF EXISTS users;

-- ---------------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------------
CREATE TABLE users (
    user_id       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    full_name     VARCHAR(120)              NOT NULL,
    email         VARCHAR(255)              NOT NULL,
    phone         VARCHAR(15)               NOT NULL,
    password_hash VARCHAR(255)              NOT NULL,
    role          ENUM('passenger','admin') NOT NULL DEFAULT 'passenger',
    created_at    DATETIME                  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- stations
-- ---------------------------------------------------------------------------
CREATE TABLE stations (
    station_id   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    station_code VARCHAR(10)  NOT NULL,
    station_name VARCHAR(120) NOT NULL,
    city         VARCHAR(80)  NOT NULL,
    UNIQUE KEY uq_stations_code (station_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- routes
-- ---------------------------------------------------------------------------
CREATE TABLE routes (
    route_id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    route_name          VARCHAR(120) NOT NULL,
    origin_station_id   INT UNSIGNED NOT NULL,
    terminal_station_id INT UNSIGNED NOT NULL,
    CONSTRAINT fk_routes_origin   FOREIGN KEY (origin_station_id)   REFERENCES stations(station_id),
    CONSTRAINT fk_routes_terminal FOREIGN KEY (terminal_station_id) REFERENCES stations(station_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- route_stops
-- ---------------------------------------------------------------------------
CREATE TABLE route_stops (
    stop_id                 INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    route_id                INT UNSIGNED      NOT NULL,
    station_id              INT UNSIGNED      NOT NULL,
    stop_sequence           SMALLINT UNSIGNED NOT NULL,
    distance_from_origin_km DECIMAL(8,2)      NOT NULL DEFAULT 0.00,
    arrival_offset_min      INT               NOT NULL DEFAULT 0,
    departure_offset_min    INT               NOT NULL DEFAULT 0,
    CONSTRAINT fk_rs_route   FOREIGN KEY (route_id)   REFERENCES routes(route_id),
    CONSTRAINT fk_rs_station FOREIGN KEY (station_id) REFERENCES stations(station_id),
    UNIQUE KEY uq_rs_route_seq (route_id, stop_sequence)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- trains
-- ---------------------------------------------------------------------------
CREATE TABLE trains (
    train_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    train_number VARCHAR(10)  NOT NULL,
    train_name   VARCHAR(120) NOT NULL,
    route_id     INT UNSIGNED NOT NULL,
    CONSTRAINT fk_trains_route FOREIGN KEY (route_id) REFERENCES routes(route_id),
    UNIQUE KEY uq_trains_number (train_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- coach_classes
-- ---------------------------------------------------------------------------
CREATE TABLE coach_classes (
    class_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    train_id    INT UNSIGNED NOT NULL,
    class_name  ENUM('Sleeper','AC_3Tier','AC_2Tier','First_Class') NOT NULL,
    total_seats SMALLINT UNSIGNED NOT NULL,
    fare_per_km DECIMAL(6,4)      NOT NULL,
    CONSTRAINT fk_cc_train FOREIGN KEY (train_id) REFERENCES trains(train_id),
    UNIQUE KEY uq_cc_train_class (train_id, class_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- seats
-- ---------------------------------------------------------------------------
CREATE TABLE seats (
    seat_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    class_id    INT UNSIGNED NOT NULL,
    seat_number VARCHAR(10)  NOT NULL,
    CONSTRAINT fk_seats_class FOREIGN KEY (class_id) REFERENCES coach_classes(class_id),
    UNIQUE KEY uq_seats_class_num (class_id, seat_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- schedules
-- ---------------------------------------------------------------------------
CREATE TABLE schedules (
    schedule_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    train_id       INT UNSIGNED NOT NULL,
    departure_date DATE         NOT NULL,
    departure_time TIME         NOT NULL,
    status         ENUM('Active','Cancelled') NOT NULL DEFAULT 'Active',
    CONSTRAINT fk_sched_train FOREIGN KEY (train_id) REFERENCES trains(train_id),
    UNIQUE KEY uq_sched_train_date (train_id, departure_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- bookings
-- ---------------------------------------------------------------------------
CREATE TABLE bookings (
    booking_id        INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    pnr               VARCHAR(10)   NOT NULL,
    user_id           INT UNSIGNED  NOT NULL,
    schedule_id       INT UNSIGNED  NOT NULL,
    class_id          INT UNSIGNED  NOT NULL,
    source_stop_id    INT UNSIGNED  NOT NULL,
    dest_stop_id      INT UNSIGNED  NOT NULL,
    total_fare        DECIMAL(10,2) NOT NULL,
    status            ENUM('Confirmed','Waitlisted','Cancelled') NOT NULL DEFAULT 'Confirmed',
    waitlist_position SMALLINT UNSIGNED NULL,
    booked_at         DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_bk_user     FOREIGN KEY (user_id)        REFERENCES users(user_id),
    CONSTRAINT fk_bk_schedule FOREIGN KEY (schedule_id)    REFERENCES schedules(schedule_id),
    CONSTRAINT fk_bk_class    FOREIGN KEY (class_id)       REFERENCES coach_classes(class_id),
    CONSTRAINT fk_bk_src_stop FOREIGN KEY (source_stop_id) REFERENCES route_stops(stop_id),
    CONSTRAINT fk_bk_dst_stop FOREIGN KEY (dest_stop_id)   REFERENCES route_stops(stop_id),
    UNIQUE KEY uq_bookings_pnr (pnr),
    INDEX idx_bk_user     (user_id),
    INDEX idx_bk_schedule (schedule_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- booking_passengers
-- ---------------------------------------------------------------------------
CREATE TABLE booking_passengers (
    bp_id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    booking_id     INT UNSIGNED  NOT NULL,
    passenger_name VARCHAR(120)  NOT NULL,
    age            TINYINT UNSIGNED NOT NULL,
    gender         ENUM('M','F','Other') NOT NULL,
    CONSTRAINT fk_bp_booking FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------------
-- booking_seats
-- ---------------------------------------------------------------------------
CREATE TABLE booking_seats (
    bs_id      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    booking_id INT UNSIGNED NOT NULL,
    seat_id    INT UNSIGNED NOT NULL,
    CONSTRAINT fk_bs_booking FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE,
    CONSTRAINT fk_bs_seat    FOREIGN KEY (seat_id)    REFERENCES seats(seat_id),
    UNIQUE KEY uq_bs_seat_booking (seat_id, booking_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
