-- Compute the fare for a journey between two stops in a given coach class

SELECT
    (dst.distance_from_origin_km - src.distance_from_origin_km) * cc.fare_per_km AS total_fare
FROM route_stops src
JOIN route_stops dst ON dst.stop_id = :dest_stop_id
JOIN coach_classes cc ON cc.class_id = :class_id
WHERE src.stop_id = :source_stop_id;
