-- =============================================================================
-- Booking Transaction Documentation
-- All steps are executed programmatically in BookingService.create_booking()
-- within a single database transaction.
-- =============================================================================

-- Step 1: Lock target seats to prevent double-booking (MySQL only)
-- SELECT seat_id FROM seats
-- WHERE seat_id IN (:seat_id_1, :seat_id_2, ...)
-- FOR UPDATE;

-- Step 2: Re-check availability — count confirmed bookings vs total_seats
-- SELECT cc.total_seats,
--        COALESCE(COUNT(b.booking_id), 0) AS confirmed_count
-- FROM coach_classes cc
-- LEFT JOIN bookings b ON b.schedule_id = :schedule_id
--                      AND b.class_id = :class_id
--                      AND b.status = 'Confirmed'
-- WHERE cc.class_id = :class_id
-- GROUP BY cc.total_seats;

-- Step 3: Insert the booking record
-- INSERT INTO bookings
--     (pnr, user_id, schedule_id, class_id, source_stop_id, dest_stop_id,
--      total_fare, status, waitlist_position)
-- VALUES
--     (:pnr, :user_id, :schedule_id, :class_id, :source_stop_id, :dest_stop_id,
--      :total_fare, :status, :waitlist_position);

-- Step 4: Insert one row per passenger
-- INSERT INTO booking_passengers (booking_id, passenger_name, age, gender)
-- VALUES (:booking_id, :passenger_name, :age, :gender);

-- Step 5: Insert one row per seat (Confirmed bookings only)
-- INSERT INTO booking_seats (booking_id, seat_id)
-- VALUES (:booking_id, :seat_id);

-- On success: COMMIT
-- On any exception: ROLLBACK
