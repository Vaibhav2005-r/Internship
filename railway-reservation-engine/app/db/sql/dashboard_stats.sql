-- dashboard_stats.sql
-- Returns four scalar aggregates for the admin dashboard.
-- Requirements: 9.1

SELECT
    (
        SELECT COUNT(*)
        FROM   bookings
        WHERE  status    = 'Confirmed'
          AND  DATE(booked_at) = CURDATE()
    ) AS bookings_today,

    (
        SELECT COALESCE(SUM(total_fare), 0)
        FROM   bookings
        WHERE  status    = 'Confirmed'
          AND  DATE(booked_at) = CURDATE()
    ) AS revenue_today,

    (
        SELECT COUNT(*)
        FROM   trains
    ) AS total_trains,

    (
        SELECT COUNT(*)
        FROM   booking_passengers bp
        JOIN   bookings b ON b.booking_id = bp.booking_id
        WHERE  b.status = 'Confirmed'
    ) AS total_passengers;
