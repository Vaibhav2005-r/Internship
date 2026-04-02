-- Return seat availability for a specific schedule and coach class

SELECT
    se.seat_id,
    se.seat_number,
    CASE
        WHEN b.status = 'Confirmed'  THEN 'Booked'
        WHEN b.status = 'Waitlisted' THEN 'Waitlisted'
        ELSE 'Available'
    END AS seat_status
FROM seats se
LEFT JOIN (
    SELECT bs.seat_id, b.status
    FROM booking_seats bs
    JOIN bookings b ON b.booking_id = bs.booking_id
    WHERE b.schedule_id = :schedule_id AND b.status IN ('Confirmed', 'Waitlisted')
) AS b ON b.seat_id = se.seat_id
WHERE se.class_id = :class_id
ORDER BY se.seat_number;
