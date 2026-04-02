-- occupancy_report.sql
-- Per-schedule, per-class occupancy breakdown.
-- Requirements: 9.3, 9.4

SELECT
    t.train_number,
    t.train_name,
    cc.class_name,
    s.departure_date,
    cc.total_seats,
    COUNT(b.booking_id)                                          AS confirmed_bookings,
    ROUND(COUNT(b.booking_id) / cc.total_seats * 100, 2)        AS occupancy_pct
FROM       schedules     s
JOIN       trains        t  ON t.train_id  = s.train_id
JOIN       coach_classes cc ON cc.train_id = t.train_id
LEFT JOIN  bookings      b  ON b.schedule_id = s.schedule_id
                           AND b.class_id    = cc.class_id
                           AND b.status      = 'Confirmed'
WHERE  s.status != 'Cancelled'
GROUP BY
    s.schedule_id,
    t.train_number,
    t.train_name,
    cc.class_id,
    cc.class_name,
    s.departure_date,
    cc.total_seats
ORDER BY occupancy_pct DESC;
