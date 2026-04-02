-- revenue_report.sql
-- Revenue grouped by coach class for a given date range.
-- Bind params: :date_from, :date_to, :class_id (pass NULL to include all classes)
-- Requirements: 9.5

SELECT
    cc.class_name,
    COUNT(b.booking_id)  AS booking_count,
    SUM(b.total_fare)    AS total_revenue
FROM   bookings      b
JOIN   coach_classes cc ON cc.class_id = b.class_id
WHERE  b.status = 'Confirmed'
  AND  DATE(b.booked_at) BETWEEN :date_from AND :date_to
  AND  (:class_id IS NULL OR cc.class_id = :class_id)
GROUP BY cc.class_id, cc.class_name
ORDER BY total_revenue DESC;
