-- =============================================================================
-- Railway Reservation and Availability Engine — Seed Data
-- =============================================================================
-- Run AFTER schema.sql. Uses SET FOREIGN_KEY_CHECKS=0 to allow inserts in any
-- order, then re-enables checks at the end.
-- =============================================================================

SET FOREIGN_KEY_CHECKS = 0;

-- ---------------------------------------------------------------------------
-- TRUNCATE all tables (reverse FK order)
-- ---------------------------------------------------------------------------
TRUNCATE TABLE booking_seats;
TRUNCATE TABLE booking_passengers;
TRUNCATE TABLE bookings;
TRUNCATE TABLE schedules;
TRUNCATE TABLE seats;
TRUNCATE TABLE coach_classes;
TRUNCATE TABLE trains;
TRUNCATE TABLE route_stops;
TRUNCATE TABLE routes;
TRUNCATE TABLE stations;
TRUNCATE TABLE users;

-- ---------------------------------------------------------------------------
-- USERS  (2 users: 1 admin + 1 passenger)
-- Password for both: password123
-- Hash: $2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW
-- ---------------------------------------------------------------------------
INSERT INTO users (user_id, full_name, email, phone, password_hash, role, created_at) VALUES
(1, 'Admin User',       'admin@railway.in',     '9000000001', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'admin',     '2025-01-01 08:00:00'),
(2, 'Rahul Sharma',     'rahul@example.com',    '9876543210', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'passenger', '2025-01-05 10:30:00'),
(3, 'Priya Patel',      'priya@example.com',    '9876543211', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'passenger', '2025-01-06 11:00:00'),
(4, 'Amit Kumar',       'amit@example.com',     '9876543212', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'passenger', '2025-01-07 09:15:00'),
(5, 'Sunita Verma',     'sunita@example.com',   '9876543213', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'passenger', '2025-01-08 14:00:00');

-- ---------------------------------------------------------------------------
-- STATIONS (12 real Indian railway stations)
-- ---------------------------------------------------------------------------
INSERT INTO stations (station_id, station_code, station_name, city) VALUES
(1,  'NDLS', 'New Delhi',          'New Delhi'),
(2,  'MMCT', 'Mumbai Central',     'Mumbai'),
(3,  'MAS',  'Chennai Central',    'Chennai'),
(4,  'HWH',  'Howrah Junction',    'Kolkata'),
(5,  'BCT',  'Bandra Terminus',    'Mumbai'),
(6,  'PUNE', 'Pune Junction',      'Pune'),
(7,  'SBC',  'Bangalore City',     'Bangalore'),
(8,  'HYB',  'Hyderabad Deccan',   'Hyderabad'),
(9,  'ADI',  'Ahmedabad Junction', 'Ahmedabad'),
(10, 'JP',   'Jaipur Junction',    'Jaipur'),
(11, 'LKO',  'Lucknow Charbagh',   'Lucknow'),
(12, 'PNBE', 'Patna Junction',     'Patna');

-- ---------------------------------------------------------------------------
-- ROUTES (5 routes)
-- Route 1: Delhi → Mumbai  (via Jaipur, Ahmedabad)
-- Route 2: Delhi → Chennai (via Lucknow, Patna, Howrah)  [long route]
-- Route 3: Delhi → Kolkata (via Lucknow, Patna)
-- Route 4: Mumbai → Bangalore (via Pune, Hyderabad)
-- Route 5: Delhi → Jaipur  (direct)
-- ---------------------------------------------------------------------------
INSERT INTO routes (route_id, route_name, origin_station_id, terminal_station_id) VALUES
(1, 'Delhi-Mumbai Express',     1,  2),
(2, 'Delhi-Chennai Mail',       1,  3),
(3, 'Delhi-Kolkata Rajdhani',   1,  4),
(4, 'Mumbai-Bangalore Express', 2,  7),
(5, 'Delhi-Jaipur Intercity',   1, 10);

-- ---------------------------------------------------------------------------
-- ROUTE_STOPS
-- ---------------------------------------------------------------------------
-- Route 1: Delhi → Jaipur → Ahmedabad → Mumbai Central
INSERT INTO route_stops (stop_id, route_id, station_id, stop_sequence, distance_from_origin_km, arrival_offset_min, departure_offset_min) VALUES
(1,  1,  1, 1,    0.00,    0,    0),   -- NDLS  origin
(2,  1, 10, 2,  308.00,  240,  245),   -- JP
(3,  1,  9, 3,  934.00,  660,  665),   -- ADI
(4,  1,  2, 4, 1384.00, 1020, 1020),   -- MMCT  terminal

-- Route 2: Delhi → Lucknow → Patna → Howrah → Chennai
(5,  2,  1, 1,    0.00,    0,    0),   -- NDLS
(6,  2, 11, 2,  497.00,  360,  365),   -- LKO
(7,  2, 12, 3,  991.00,  720,  725),   -- PNBE
(8,  2,  4, 4, 1441.00, 1080, 1085),   -- HWH
(9,  2,  3, 5, 2175.00, 1680, 1680),   -- MAS  terminal

-- Route 3: Delhi → Lucknow → Patna → Howrah
(10, 3,  1, 1,    0.00,    0,    0),   -- NDLS
(11, 3, 11, 2,  497.00,  360,  365),   -- LKO
(12, 3, 12, 3,  991.00,  720,  725),   -- PNBE
(13, 3,  4, 4, 1441.00, 1080, 1080),   -- HWH  terminal

-- Route 4: Mumbai Central → Pune → Hyderabad → Bangalore
(14, 4,  2, 1,    0.00,    0,    0),   -- MMCT
(15, 4,  6, 2,  192.00,  180,  185),   -- PUNE
(16, 4,  8, 3,  711.00,  600,  605),   -- HYB
(17, 4,  7, 4, 1143.00,  960,  960),   -- SBC  terminal

-- Route 5: Delhi → Jaipur (direct)
(18, 5,  1, 1,    0.00,    0,    0),   -- NDLS
(19, 5, 10, 2,  308.00,  240,  240);   -- JP   terminal

-- ---------------------------------------------------------------------------
-- TRAINS (8 trains)
-- ---------------------------------------------------------------------------
INSERT INTO trains (train_id, train_number, train_name, route_id) VALUES
(1, '12951', 'Mumbai Rajdhani',         1),
(2, '12953', 'August Kranti Rajdhani',  1),
(3, '12621', 'Tamil Nadu Express',      2),
(4, '12301', 'Howrah Rajdhani',         3),
(5, '12431', 'Thiruvananthapuram Raj',  3),
(6, '11301', 'Udyan Express',           4),
(7, '12955', 'Ahmedabad Rajdhani',      1),
(8, '12015', 'Ajmer Shatabdi',          5);

-- ---------------------------------------------------------------------------
-- COACH_CLASSES  (4 classes per train)
-- Sleeper: 72 seats, AC_3Tier: 64 seats, AC_2Tier: 46 seats, First_Class: 18 seats
-- ---------------------------------------------------------------------------
INSERT INTO coach_classes (class_id, train_id, class_name, total_seats, fare_per_km) VALUES
-- Train 1 (Mumbai Rajdhani)
(1,  1, 'Sleeper',     72, 0.4500),
(2,  1, 'AC_3Tier',    64, 1.0000),
(3,  1, 'AC_2Tier',    46, 1.4500),
(4,  1, 'First_Class', 18, 2.2000),
-- Train 2 (August Kranti)
(5,  2, 'Sleeper',     72, 0.4500),
(6,  2, 'AC_3Tier',    64, 1.0000),
(7,  2, 'AC_2Tier',    46, 1.4500),
(8,  2, 'First_Class', 18, 2.2000),
-- Train 3 (Tamil Nadu Express)
(9,  3, 'Sleeper',     72, 0.4200),
(10, 3, 'AC_3Tier',    64, 0.9500),
(11, 3, 'AC_2Tier',    46, 1.4000),
(12, 3, 'First_Class', 18, 2.1000),
-- Train 4 (Howrah Rajdhani)
(13, 4, 'Sleeper',     72, 0.4500),
(14, 4, 'AC_3Tier',    64, 1.0000),
(15, 4, 'AC_2Tier',    46, 1.4500),
(16, 4, 'First_Class', 18, 2.2000),
-- Train 5 (Thiruvananthapuram Raj)
(17, 5, 'Sleeper',     72, 0.4500),
(18, 5, 'AC_3Tier',    64, 1.0000),
(19, 5, 'AC_2Tier',    46, 1.4500),
(20, 5, 'First_Class', 18, 2.2000),
-- Train 6 (Udyan Express)
(21, 6, 'Sleeper',     72, 0.4000),
(22, 6, 'AC_3Tier',    64, 0.9000),
(23, 6, 'AC_2Tier',    46, 1.3500),
(24, 6, 'First_Class', 18, 2.0000),
-- Train 7 (Ahmedabad Rajdhani)
(25, 7, 'Sleeper',     72, 0.4500),
(26, 7, 'AC_3Tier',    64, 1.0000),
(27, 7, 'AC_2Tier',    46, 1.4500),
(28, 7, 'First_Class', 18, 2.2000),
-- Train 8 (Ajmer Shatabdi)
(29, 8, 'Sleeper',     72, 0.3500),
(30, 8, 'AC_3Tier',    64, 0.8000),
(31, 8, 'AC_2Tier',    46, 1.2000),
(32, 8, 'First_Class', 18, 1.8000);


-- ---------------------------------------------------------------------------
-- SEATS
-- Sleeper (class_ids 1,5,9,13,17,21,25,29): S1-1..S1-72
-- AC_3Tier (class_ids 2,6,10,14,18,22,26,30): A1-1..A1-64
-- AC_2Tier (class_ids 3,7,11,15,19,23,27,31): B1-1..B1-46
-- First_Class (class_ids 4,8,12,16,20,24,28,32): F1-1..F1-18
-- We generate seats for all 32 coach_classes.
-- ---------------------------------------------------------------------------

-- Helper: generate seat rows using a numbers trick via a cross-join CTE.
-- Since this is a seed file we write explicit INSERTs for a representative
-- subset: full seats for trains 1-2 (used in bookings), abbreviated for rest.

-- ---- Train 1 coach_classes: 1(SL/72), 2(3A/64), 3(2A/46), 4(FC/18) ----
INSERT INTO seats (class_id, seat_number)
SELECT 1, CONCAT('S1-', n) FROM (
  WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 72)
  SELECT n FROM nums
) t;

INSERT INTO seats (class_id, seat_number)
SELECT 2, CONCAT('A1-', n) FROM (
  WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 64)
  SELECT n FROM nums
) t;

INSERT INTO seats (class_id, seat_number)
SELECT 3, CONCAT('B1-', n) FROM (
  WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 46)
  SELECT n FROM nums
) t;

INSERT INTO seats (class_id, seat_number)
SELECT 4, CONCAT('F1-', n) FROM (
  WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 18)
  SELECT n FROM nums
) t;

-- ---- Train 2 coach_classes: 5(SL/72), 6(3A/64), 7(2A/46), 8(FC/18) ----
INSERT INTO seats (class_id, seat_number)
SELECT 5, CONCAT('S1-', n) FROM (
  WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 72)
  SELECT n FROM nums
) t;

INSERT INTO seats (class_id, seat_number)
SELECT 6, CONCAT('A1-', n) FROM (
  WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 64)
  SELECT n FROM nums
) t;

INSERT INTO seats (class_id, seat_number)
SELECT 7, CONCAT('B1-', n) FROM (
  WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 46)
  SELECT n FROM nums
) t;

INSERT INTO seats (class_id, seat_number)
SELECT 8, CONCAT('F1-', n) FROM (
  WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 18)
  SELECT n FROM nums
) t;

-- ---- Train 3 coach_classes: 9,10,11,12 ----
INSERT INTO seats (class_id, seat_number)
SELECT 9,  CONCAT('S1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 72) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 10, CONCAT('A1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 64) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 11, CONCAT('B1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 46) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 12, CONCAT('F1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 18) SELECT n FROM nums) t;

-- ---- Train 4 coach_classes: 13,14,15,16 ----
INSERT INTO seats (class_id, seat_number)
SELECT 13, CONCAT('S1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 72) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 14, CONCAT('A1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 64) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 15, CONCAT('B1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 46) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 16, CONCAT('F1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 18) SELECT n FROM nums) t;

-- ---- Train 5 coach_classes: 17,18,19,20 ----
INSERT INTO seats (class_id, seat_number)
SELECT 17, CONCAT('S1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 72) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 18, CONCAT('A1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 64) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 19, CONCAT('B1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 46) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 20, CONCAT('F1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 18) SELECT n FROM nums) t;

-- ---- Train 6 coach_classes: 21,22,23,24 ----
INSERT INTO seats (class_id, seat_number)
SELECT 21, CONCAT('S1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 72) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 22, CONCAT('A1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 64) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 23, CONCAT('B1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 46) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 24, CONCAT('F1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 18) SELECT n FROM nums) t;

-- ---- Train 7 coach_classes: 25,26,27,28 ----
INSERT INTO seats (class_id, seat_number)
SELECT 25, CONCAT('S1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 72) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 26, CONCAT('A1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 64) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 27, CONCAT('B1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 46) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 28, CONCAT('F1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 18) SELECT n FROM nums) t;

-- ---- Train 8 coach_classes: 29,30,31,32 ----
INSERT INTO seats (class_id, seat_number)
SELECT 29, CONCAT('S1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 72) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 30, CONCAT('A1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 64) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 31, CONCAT('B1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 46) SELECT n FROM nums) t;
INSERT INTO seats (class_id, seat_number)
SELECT 32, CONCAT('F1-', n) FROM (WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n < 18) SELECT n FROM nums) t;

-- ---------------------------------------------------------------------------
-- SCHEDULES (10 schedules across 2026)
-- ---------------------------------------------------------------------------
INSERT INTO schedules (schedule_id, train_id, departure_date, departure_time, status) VALUES
(1,  1, '2026-03-10', '16:00:00', 'Active'),   -- Mumbai Rajdhani
(2,  1, '2026-03-15', '16:00:00', 'Active'),
(3,  2, '2026-03-11', '17:30:00', 'Active'),   -- August Kranti
(4,  3, '2026-03-12', '22:00:00', 'Active'),   -- Tamil Nadu Express
(5,  3, '2026-03-20', '22:00:00', 'Active'),
(6,  4, '2026-03-13', '17:00:00', 'Active'),   -- Howrah Rajdhani
(7,  4, '2026-04-01', '17:00:00', 'Active'),
(8,  6, '2026-03-14', '08:00:00', 'Active'),   -- Udyan Express
(9,  7, '2026-03-16', '19:55:00', 'Active'),   -- Ahmedabad Rajdhani
(10, 8, '2026-03-17', '06:10:00', 'Active');   -- Ajmer Shatabdi

-- ---------------------------------------------------------------------------
-- BOOKINGS + BOOKING_PASSENGERS + BOOKING_SEATS
--
-- Strategy:
--   • Bookings 1-40  : schedule 1 (train 1, 2026-03-10), class 1 (Sleeper/72)
--   • Bookings 41-70 : schedule 1,                       class 2 (AC_3Tier/64)
--   • Bookings 71-85 : schedule 4 (train 3, 2026-03-12), class 9 (Sleeper/72)
--   • Bookings 86-100: schedule 6 (train 4, 2026-03-13), class 13 (Sleeper/72)
--
-- source_stop_id / dest_stop_id reference route_stops:
--   Route 1 stops: 1(NDLS), 2(JP), 3(ADI), 4(MMCT)
--   Route 2 stops: 5(NDLS), 6(LKO), 7(PNBE), 8(HWH), 9(MAS)
--   Route 3 stops: 10(NDLS), 11(LKO), 12(PNBE), 13(HWH)
--
-- Seat IDs:
--   class_id=1  (Train1 Sleeper):   seat_ids 1-72
--   class_id=2  (Train1 AC_3Tier):  seat_ids 73-136
--   class_id=9  (Train3 Sleeper):   seat_ids 289-360  (after 4 classes × 8 trains before)
--   class_id=13 (Train4 Sleeper):   seat_ids 433-504
--
-- NOTE: Seat IDs are AUTO_INCREMENT so actual IDs depend on insertion order.
-- We use a subquery pattern to look up seat_ids by (class_id, seat_number).
-- ---------------------------------------------------------------------------

-- ---- Bookings 1-40: schedule 1, class 1 (Sleeper), NDLS→MMCT ----
-- fare = (1384 - 0) * 0.45 = 622.80
INSERT INTO bookings (booking_id, pnr, user_id, schedule_id, class_id, source_stop_id, dest_stop_id, total_fare, status, waitlist_position, booked_at) VALUES
(1,  'PNR0000001', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:00:00'),
(2,  'PNR0000002', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:05:00'),
(3,  'PNR0000003', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:10:00'),
(4,  'PNR0000004', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:15:00'),
(5,  'PNR0000005', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:20:00'),
(6,  'PNR0000006', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:25:00'),
(7,  'PNR0000007', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:30:00'),
(8,  'PNR0000008', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:35:00'),
(9,  'PNR0000009', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:40:00'),
(10, 'PNR0000010', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 09:45:00'),
(11, 'PNR0000011', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:00:00'),
(12, 'PNR0000012', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:05:00'),
(13, 'PNR0000013', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:10:00'),
(14, 'PNR0000014', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:15:00'),
(15, 'PNR0000015', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:20:00'),
(16, 'PNR0000016', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:25:00'),
(17, 'PNR0000017', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:30:00'),
(18, 'PNR0000018', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:35:00'),
(19, 'PNR0000019', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:40:00'),
(20, 'PNR0000020', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-10 10:45:00'),
(21, 'PNR0000021', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:00:00'),
(22, 'PNR0000022', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:05:00'),
(23, 'PNR0000023', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:10:00'),
(24, 'PNR0000024', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:15:00'),
(25, 'PNR0000025', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:20:00'),
(26, 'PNR0000026', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:25:00'),
(27, 'PNR0000027', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:30:00'),
(28, 'PNR0000028', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:35:00'),
(29, 'PNR0000029', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:40:00'),
(30, 'PNR0000030', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-11 09:45:00'),
(31, 'PNR0000031', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:00:00'),
(32, 'PNR0000032', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:05:00'),
(33, 'PNR0000033', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:10:00'),
(34, 'PNR0000034', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:15:00'),
(35, 'PNR0000035', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:20:00'),
(36, 'PNR0000036', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:25:00'),
(37, 'PNR0000037', 2, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:30:00'),
(38, 'PNR0000038', 3, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:35:00'),
(39, 'PNR0000039', 4, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:40:00'),
(40, 'PNR0000040', 5, 1, 1, 1, 4, 622.80, 'Confirmed', NULL, '2026-01-12 09:45:00');

-- ---- Bookings 41-70: schedule 1, class 2 (AC_3Tier), NDLS→MMCT ----
-- fare = (1384 - 0) * 1.00 = 1384.00
INSERT INTO bookings (booking_id, pnr, user_id, schedule_id, class_id, source_stop_id, dest_stop_id, total_fare, status, waitlist_position, booked_at) VALUES
(41, 'PNR0000041', 2, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:00:00'),
(42, 'PNR0000042', 3, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:05:00'),
(43, 'PNR0000043', 4, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:10:00'),
(44, 'PNR0000044', 5, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:15:00'),
(45, 'PNR0000045', 2, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:20:00'),
(46, 'PNR0000046', 3, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:25:00'),
(47, 'PNR0000047', 4, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:30:00'),
(48, 'PNR0000048', 5, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:35:00'),
(49, 'PNR0000049', 2, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:40:00'),
(50, 'PNR0000050', 3, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-13 09:45:00'),
(51, 'PNR0000051', 4, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:00:00'),
(52, 'PNR0000052', 5, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:05:00'),
(53, 'PNR0000053', 2, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:10:00'),
(54, 'PNR0000054', 3, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:15:00'),
(55, 'PNR0000055', 4, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:20:00'),
(56, 'PNR0000056', 5, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:25:00'),
(57, 'PNR0000057', 2, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:30:00'),
(58, 'PNR0000058', 3, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:35:00'),
(59, 'PNR0000059', 4, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:40:00'),
(60, 'PNR0000060', 5, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-14 09:45:00'),
(61, 'PNR0000061', 2, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:00:00'),
(62, 'PNR0000062', 3, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:05:00'),
(63, 'PNR0000063', 4, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:10:00'),
(64, 'PNR0000064', 5, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:15:00'),
(65, 'PNR0000065', 2, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:20:00'),
(66, 'PNR0000066', 3, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:25:00'),
(67, 'PNR0000067', 4, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:30:00'),
(68, 'PNR0000068', 5, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:35:00'),
(69, 'PNR0000069', 2, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:40:00'),
(70, 'PNR0000070', 3, 1, 2, 1, 4, 1384.00, 'Confirmed', NULL, '2026-01-15 09:45:00');

-- ---- Bookings 71-85: schedule 4 (Tamil Nadu Express, 2026-03-12), class 9 (Sleeper) ----
-- Route 2 stops: 5(NDLS)→9(MAS), fare = (2175-0)*0.42 = 913.50
INSERT INTO bookings (booking_id, pnr, user_id, schedule_id, class_id, source_stop_id, dest_stop_id, total_fare, status, waitlist_position, booked_at) VALUES
(71, 'PNR0000071', 2, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:00:00'),
(72, 'PNR0000072', 3, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:05:00'),
(73, 'PNR0000073', 4, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:10:00'),
(74, 'PNR0000074', 5, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:15:00'),
(75, 'PNR0000075', 2, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:20:00'),
(76, 'PNR0000076', 3, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:25:00'),
(77, 'PNR0000077', 4, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:30:00'),
(78, 'PNR0000078', 5, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:35:00'),
(79, 'PNR0000079', 2, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:40:00'),
(80, 'PNR0000080', 3, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-16 09:45:00'),
(81, 'PNR0000081', 4, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-17 09:00:00'),
(82, 'PNR0000082', 5, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-17 09:05:00'),
(83, 'PNR0000083', 2, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-17 09:10:00'),
(84, 'PNR0000084', 3, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-17 09:15:00'),
(85, 'PNR0000085', 4, 4, 9,  5, 9, 913.50, 'Confirmed', NULL, '2026-01-17 09:20:00');

-- ---- Bookings 86-100: schedule 6 (Howrah Rajdhani, 2026-03-13), class 13 (Sleeper) ----
-- Route 3 stops: 10(NDLS)→13(HWH), fare = (1441-0)*0.45 = 648.45
INSERT INTO bookings (booking_id, pnr, user_id, schedule_id, class_id, source_stop_id, dest_stop_id, total_fare, status, waitlist_position, booked_at) VALUES
(86,  'PNR0000086', 2, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:00:00'),
(87,  'PNR0000087', 3, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:05:00'),
(88,  'PNR0000088', 4, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:10:00'),
(89,  'PNR0000089', 5, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:15:00'),
(90,  'PNR0000090', 2, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:20:00'),
(91,  'PNR0000091', 3, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:25:00'),
(92,  'PNR0000092', 4, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:30:00'),
(93,  'PNR0000093', 5, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:35:00'),
(94,  'PNR0000094', 2, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:40:00'),
(95,  'PNR0000095', 3, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-18 09:45:00'),
(96,  'PNR0000096', 4, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-19 09:00:00'),
(97,  'PNR0000097', 5, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-19 09:05:00'),
(98,  'PNR0000098', 2, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-19 09:10:00'),
(99,  'PNR0000099', 3, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-19 09:15:00'),
(100, 'PNR0000100', 4, 6, 13, 10, 13, 648.45, 'Confirmed', NULL, '2026-01-19 09:20:00');

-- ---------------------------------------------------------------------------
-- BOOKING_PASSENGERS  (one passenger per booking)
-- ---------------------------------------------------------------------------
INSERT INTO booking_passengers (booking_id, passenger_name, age, gender) VALUES
(1,  'Rahul Sharma',    32, 'M'), (2,  'Priya Patel',     28, 'F'),
(3,  'Amit Kumar',      45, 'M'), (4,  'Sunita Verma',    38, 'F'),
(5,  'Rahul Sharma',    32, 'M'), (6,  'Priya Patel',     28, 'F'),
(7,  'Amit Kumar',      45, 'M'), (8,  'Sunita Verma',    38, 'F'),
(9,  'Rahul Sharma',    32, 'M'), (10, 'Priya Patel',     28, 'F'),
(11, 'Amit Kumar',      45, 'M'), (12, 'Sunita Verma',    38, 'F'),
(13, 'Rahul Sharma',    32, 'M'), (14, 'Priya Patel',     28, 'F'),
(15, 'Amit Kumar',      45, 'M'), (16, 'Sunita Verma',    38, 'F'),
(17, 'Rahul Sharma',    32, 'M'), (18, 'Priya Patel',     28, 'F'),
(19, 'Amit Kumar',      45, 'M'), (20, 'Sunita Verma',    38, 'F'),
(21, 'Rahul Sharma',    32, 'M'), (22, 'Priya Patel',     28, 'F'),
(23, 'Amit Kumar',      45, 'M'), (24, 'Sunita Verma',    38, 'F'),
(25, 'Rahul Sharma',    32, 'M'), (26, 'Priya Patel',     28, 'F'),
(27, 'Amit Kumar',      45, 'M'), (28, 'Sunita Verma',    38, 'F'),
(29, 'Rahul Sharma',    32, 'M'), (30, 'Priya Patel',     28, 'F'),
(31, 'Amit Kumar',      45, 'M'), (32, 'Sunita Verma',    38, 'F'),
(33, 'Rahul Sharma',    32, 'M'), (34, 'Priya Patel',     28, 'F'),
(35, 'Amit Kumar',      45, 'M'), (36, 'Sunita Verma',    38, 'F'),
(37, 'Rahul Sharma',    32, 'M'), (38, 'Priya Patel',     28, 'F'),
(39, 'Amit Kumar',      45, 'M'), (40, 'Sunita Verma',    38, 'F'),
(41, 'Rahul Sharma',    32, 'M'), (42, 'Priya Patel',     28, 'F'),
(43, 'Amit Kumar',      45, 'M'), (44, 'Sunita Verma',    38, 'F'),
(45, 'Rahul Sharma',    32, 'M'), (46, 'Priya Patel',     28, 'F'),
(47, 'Amit Kumar',      45, 'M'), (48, 'Sunita Verma',    38, 'F'),
(49, 'Rahul Sharma',    32, 'M'), (50, 'Priya Patel',     28, 'F'),
(51, 'Amit Kumar',      45, 'M'), (52, 'Sunita Verma',    38, 'F'),
(53, 'Rahul Sharma',    32, 'M'), (54, 'Priya Patel',     28, 'F'),
(55, 'Amit Kumar',      45, 'M'), (56, 'Sunita Verma',    38, 'F'),
(57, 'Rahul Sharma',    32, 'M'), (58, 'Priya Patel',     28, 'F'),
(59, 'Amit Kumar',      45, 'M'), (60, 'Sunita Verma',    38, 'F'),
(61, 'Rahul Sharma',    32, 'M'), (62, 'Priya Patel',     28, 'F'),
(63, 'Amit Kumar',      45, 'M'), (64, 'Sunita Verma',    38, 'F'),
(65, 'Rahul Sharma',    32, 'M'), (66, 'Priya Patel',     28, 'F'),
(67, 'Amit Kumar',      45, 'M'), (68, 'Sunita Verma',    38, 'F'),
(69, 'Rahul Sharma',    32, 'M'), (70, 'Priya Patel',     28, 'F'),
(71, 'Amit Kumar',      45, 'M'), (72, 'Sunita Verma',    38, 'F'),
(73, 'Rahul Sharma',    32, 'M'), (74, 'Priya Patel',     28, 'F'),
(75, 'Amit Kumar',      45, 'M'), (76, 'Sunita Verma',    38, 'F'),
(77, 'Rahul Sharma',    32, 'M'), (78, 'Priya Patel',     28, 'F'),
(79, 'Amit Kumar',      45, 'M'), (80, 'Sunita Verma',    38, 'F'),
(81, 'Rahul Sharma',    32, 'M'), (82, 'Priya Patel',     28, 'F'),
(83, 'Amit Kumar',      45, 'M'), (84, 'Sunita Verma',    38, 'F'),
(85, 'Rahul Sharma',    32, 'M'), (86, 'Priya Patel',     28, 'F'),
(87, 'Amit Kumar',      45, 'M'), (88, 'Sunita Verma',    38, 'F'),
(89, 'Rahul Sharma',    32, 'M'), (90, 'Priya Patel',     28, 'F'),
(91, 'Amit Kumar',      45, 'M'), (92, 'Sunita Verma',    38, 'F'),
(93, 'Rahul Sharma',    32, 'M'), (94, 'Priya Patel',     28, 'F'),
(95, 'Amit Kumar',      45, 'M'), (96, 'Sunita Verma',    38, 'F'),
(97, 'Rahul Sharma',    32, 'M'), (98, 'Priya Patel',     28, 'F'),
(99, 'Amit Kumar',      45, 'M'), (100,'Sunita Verma',    38, 'F');

-- ---------------------------------------------------------------------------
-- BOOKING_SEATS
-- Each booking gets one seat. We look up seat_id by (class_id, seat_number).
-- Bookings 1-40  → class_id=1  (Sleeper), seats S1-1 through S1-40
-- Bookings 41-70 → class_id=2  (AC_3Tier), seats A1-1 through A1-30
-- Bookings 71-85 → class_id=9  (Sleeper on train 3), seats S1-1 through S1-15
-- Bookings 86-100→ class_id=13 (Sleeper on train 4), seats S1-1 through S1-15
-- ---------------------------------------------------------------------------
INSERT INTO booking_seats (booking_id, seat_id)
SELECT b.booking_id, s.seat_id
FROM (
    SELECT 1  AS booking_id, 1  AS class_id, 'S1-1'  AS seat_number UNION ALL
    SELECT 2,  1, 'S1-2'  UNION ALL SELECT 3,  1, 'S1-3'  UNION ALL SELECT 4,  1, 'S1-4'  UNION ALL
    SELECT 5,  1, 'S1-5'  UNION ALL SELECT 6,  1, 'S1-6'  UNION ALL SELECT 7,  1, 'S1-7'  UNION ALL
    SELECT 8,  1, 'S1-8'  UNION ALL SELECT 9,  1, 'S1-9'  UNION ALL SELECT 10, 1, 'S1-10' UNION ALL
    SELECT 11, 1, 'S1-11' UNION ALL SELECT 12, 1, 'S1-12' UNION ALL SELECT 13, 1, 'S1-13' UNION ALL
    SELECT 14, 1, 'S1-14' UNION ALL SELECT 15, 1, 'S1-15' UNION ALL SELECT 16, 1, 'S1-16' UNION ALL
    SELECT 17, 1, 'S1-17' UNION ALL SELECT 18, 1, 'S1-18' UNION ALL SELECT 19, 1, 'S1-19' UNION ALL
    SELECT 20, 1, 'S1-20' UNION ALL SELECT 21, 1, 'S1-21' UNION ALL SELECT 22, 1, 'S1-22' UNION ALL
    SELECT 23, 1, 'S1-23' UNION ALL SELECT 24, 1, 'S1-24' UNION ALL SELECT 25, 1, 'S1-25' UNION ALL
    SELECT 26, 1, 'S1-26' UNION ALL SELECT 27, 1, 'S1-27' UNION ALL SELECT 28, 1, 'S1-28' UNION ALL
    SELECT 29, 1, 'S1-29' UNION ALL SELECT 30, 1, 'S1-30' UNION ALL SELECT 31, 1, 'S1-31' UNION ALL
    SELECT 32, 1, 'S1-32' UNION ALL SELECT 33, 1, 'S1-33' UNION ALL SELECT 34, 1, 'S1-34' UNION ALL
    SELECT 35, 1, 'S1-35' UNION ALL SELECT 36, 1, 'S1-36' UNION ALL SELECT 37, 1, 'S1-37' UNION ALL
    SELECT 38, 1, 'S1-38' UNION ALL SELECT 39, 1, 'S1-39' UNION ALL SELECT 40, 1, 'S1-40' UNION ALL
    -- AC_3Tier bookings 41-70
    SELECT 41, 2, 'A1-1'  UNION ALL SELECT 42, 2, 'A1-2'  UNION ALL SELECT 43, 2, 'A1-3'  UNION ALL
    SELECT 44, 2, 'A1-4'  UNION ALL SELECT 45, 2, 'A1-5'  UNION ALL SELECT 46, 2, 'A1-6'  UNION ALL
    SELECT 47, 2, 'A1-7'  UNION ALL SELECT 48, 2, 'A1-8'  UNION ALL SELECT 49, 2, 'A1-9'  UNION ALL
    SELECT 50, 2, 'A1-10' UNION ALL SELECT 51, 2, 'A1-11' UNION ALL SELECT 52, 2, 'A1-12' UNION ALL
    SELECT 53, 2, 'A1-13' UNION ALL SELECT 54, 2, 'A1-14' UNION ALL SELECT 55, 2, 'A1-15' UNION ALL
    SELECT 56, 2, 'A1-16' UNION ALL SELECT 57, 2, 'A1-17' UNION ALL SELECT 58, 2, 'A1-18' UNION ALL
    SELECT 59, 2, 'A1-19' UNION ALL SELECT 60, 2, 'A1-20' UNION ALL SELECT 61, 2, 'A1-21' UNION ALL
    SELECT 62, 2, 'A1-22' UNION ALL SELECT 63, 2, 'A1-23' UNION ALL SELECT 64, 2, 'A1-24' UNION ALL
    SELECT 65, 2, 'A1-25' UNION ALL SELECT 66, 2, 'A1-26' UNION ALL SELECT 67, 2, 'A1-27' UNION ALL
    SELECT 68, 2, 'A1-28' UNION ALL SELECT 69, 2, 'A1-29' UNION ALL SELECT 70, 2, 'A1-30' UNION ALL
    -- Tamil Nadu Express Sleeper bookings 71-85
    SELECT 71, 9, 'S1-1'  UNION ALL SELECT 72, 9, 'S1-2'  UNION ALL SELECT 73, 9, 'S1-3'  UNION ALL
    SELECT 74, 9, 'S1-4'  UNION ALL SELECT 75, 9, 'S1-5'  UNION ALL SELECT 76, 9, 'S1-6'  UNION ALL
    SELECT 77, 9, 'S1-7'  UNION ALL SELECT 78, 9, 'S1-8'  UNION ALL SELECT 79, 9, 'S1-9'  UNION ALL
    SELECT 80, 9, 'S1-10' UNION ALL SELECT 81, 9, 'S1-11' UNION ALL SELECT 82, 9, 'S1-12' UNION ALL
    SELECT 83, 9, 'S1-13' UNION ALL SELECT 84, 9, 'S1-14' UNION ALL SELECT 85, 9, 'S1-15' UNION ALL
    -- Howrah Rajdhani Sleeper bookings 86-100
    SELECT 86,  13, 'S1-1'  UNION ALL SELECT 87,  13, 'S1-2'  UNION ALL SELECT 88,  13, 'S1-3'  UNION ALL
    SELECT 89,  13, 'S1-4'  UNION ALL SELECT 90,  13, 'S1-5'  UNION ALL SELECT 91,  13, 'S1-6'  UNION ALL
    SELECT 92,  13, 'S1-7'  UNION ALL SELECT 93,  13, 'S1-8'  UNION ALL SELECT 94,  13, 'S1-9'  UNION ALL
    SELECT 95,  13, 'S1-10' UNION ALL SELECT 96,  13, 'S1-11' UNION ALL SELECT 97,  13, 'S1-12' UNION ALL
    SELECT 98,  13, 'S1-13' UNION ALL SELECT 99,  13, 'S1-14' UNION ALL SELECT 100, 13, 'S1-15'
) b
JOIN seats s ON s.class_id = b.class_id AND s.seat_number = b.seat_number;

-- ---------------------------------------------------------------------------
SET FOREIGN_KEY_CHECKS = 1;
-- =============================================================================
-- Seed complete. Summary:
--   Users:              5  (1 admin, 4 passengers)
--   Stations:          12
--   Routes:             5  (with route_stops)
--   Trains:             8  (with coach_classes and seats)
--   Schedules:         10  (various dates in 2026)
--   Bookings:         100  (with booking_passengers and booking_seats)
-- =============================================================================
