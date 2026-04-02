import os
from datetime import date, timedelta
from app import create_app
from app.extensions import db
from sqlalchemy import text
from app.services.admin_service import AdminService
import random

def seed_future_routes():
    app = create_app()
    with app.app_context():
        # First check if we already have the new station
        try:
            goa_id = AdminService.create_station('MAO', 'Madgaon Junction', 'Goa')
        except ValueError:
            # Already exists
            row = db.session.execute(text("SELECT station_id FROM stations WHERE station_code = 'MAO'")).fetchone()
            goa_id = row[0]

        try:
            agra_id = AdminService.create_station('AGC', 'Agra Cantt', 'Agra')
        except ValueError:
            row = db.session.execute(text("SELECT station_id FROM stations WHERE station_code = 'AGC'")).fetchone()
            agra_id = row[0]
            
        ndls_id = 1
        mmct_id = 2

        # Create new Route: Delhi to Goa via Agra
        route1_id = AdminService.create_route(
            name="Delhi-Goa Superfast",
            origin_id=ndls_id,
            terminal_id=goa_id,
            stops=[
                {"station_id": ndls_id, "stop_sequence": 1, "distance_from_origin_km": 0, "arrival_offset_min": 0, "departure_offset_min": 0},
                {"station_id": agra_id, "stop_sequence": 2, "distance_from_origin_km": 200, "arrival_offset_min": 180, "departure_offset_min": 190},
                {"station_id": goa_id, "stop_sequence": 3, "distance_from_origin_km": 1900, "arrival_offset_min": 1440, "departure_offset_min": 1440},
            ]
        )

        # Create new Route: Mumbai to Goa
        route2_id = AdminService.create_route(
            name="Mumbai-Goa Shatabdi",
            origin_id=mmct_id,
            terminal_id=goa_id,
            stops=[
                {"station_id": mmct_id, "stop_sequence": 1, "distance_from_origin_km": 0, "arrival_offset_min": 0, "departure_offset_min": 0},
                {"station_id": goa_id, "stop_sequence": 2, "distance_from_origin_km": 600, "arrival_offset_min": 480, "departure_offset_min": 480},
            ]
        )

        # Create Trains
        train1_id = AdminService.create_train(
            train_number="12432",
            train_name="Goa Sampark Kranti",
            route_id=route1_id,
            coach_classes=[
                {"class_name": "Sleeper", "total_seats": 72, "fare_per_km": 0.45},
                {"class_name": "AC_3Tier", "total_seats": 64, "fare_per_km": 1.00},
            ]
        )

        train2_id = AdminService.create_train(
            train_number="12051",
            train_name="Jan Shatabdi Express",
            route_id=route2_id,
            coach_classes=[
                {"class_name": "AC_3Tier", "total_seats": 64, "fare_per_km": 1.20},
                {"class_name": "First_Class", "total_seats": 18, "fare_per_km": 2.50},
            ]
        )

        # Create schedules for next 90 days from "today"
        today = date.today()
        num_days = 90
        
        schedule_count = 0
        for i in range(num_days):
            current_date = today + timedelta(days=i)
            # Train 1: Leaves Delhi daily at 06:15
            try:
                AdminService.create_schedule(train1_id, current_date.strftime('%Y-%m-%d'), "06:15:00")
                schedule_count += 1
            except ValueError:
                pass
            
            # Train 2: Leaves Mumbai daily at 05:30
            try:
                AdminService.create_schedule(train2_id, current_date.strftime('%Y-%m-%d'), "05:30:00")
                schedule_count += 1
            except ValueError:
                pass
                
            # Also randomly sprinkle existing trains to have schedules for next 3 months
            for existing_train_id in [1, 2, 3, 4, 6]:
                # 30% chance a train runs on a specific day
                if random.random() < 0.3:
                    try:
                        AdminService.create_schedule(existing_train_id, current_date.strftime('%Y-%m-%d'), "14:00:00")
                        schedule_count += 1
                    except ValueError:
                        pass

        print(f"Successfully added 2 new routes, 2 new trains, and {schedule_count} new schedules for the next 3 months.")

if __name__ == '__main__':
    seed_future_routes()
