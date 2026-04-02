-- Search for trains between two stations on a given date

SELECT
    t.train_id,
    t.train_number,
    t.train_name,
    s.departure_date,
    s.departure_time,
    s.schedule_id,
    cc.class_id,
    cc.class_name,
    cc.total_seats,
    cc.total_seats - COALESCE(booked.cnt, 0) AS available_seats,
    src_st.station_name AS source_station,
    dst_st.station_name AS dest_station,
    src.stop_id AS source_stop_id,
    dst.stop_id AS dest_stop_id,
    (dst.arrival_offset_min - src.departure_offset_min) AS journey_duration,
    (dst.distance_from_origin_km - src.distance_from_origin_km) * cc.fare_per_km AS fare
FROM trains t
JOIN routes r ON t.route_id = r.route_id
JOIN route_stops src ON src.route_id = r.route_id AND src.station_id = :source_station_id
JOIN route_stops dst ON dst.route_id = r.route_id AND dst.station_id = :dest_station_id
JOIN stations src_st ON src_st.station_id = src.station_id
JOIN stations dst_st ON dst_st.station_id = dst.station_id
JOIN schedules s ON s.train_id = t.train_id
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
