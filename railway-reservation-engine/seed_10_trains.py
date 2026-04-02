import random
import string
from datetime import timedelta, date
from app import create_app
from app.extensions import db
from sqlalchemy import text
from app.services.admin_service import AdminService

app = create_app()

def run_seed():
    with app.app_context():
        # Get all routes
        routes = AdminService.get_all_routes()
        
        # Get existing trains
        existing_trains = AdminService.get_all_trains()
        
        # Count trains per route
        route_train_counts = {}
        for r in routes:
            route_train_counts[r['route_id']] = 0
            
        for t in existing_trains:
            if t['route_id'] in route_train_counts:
                route_train_counts[t['route_id']] += 1
                
        # Classes to add to new trains
        coach_classes = [
            {"class_name": "Sleeper", "total_seats": 72, "fare_per_km": 0.40},
            {"class_name": "AC_3Tier", "total_seats": 64, "fare_per_km": 0.90},
            {"class_name": "AC_2Tier", "total_seats": 46, "fare_per_km": 1.35},
            {"class_name": "First_Class", "total_seats": 18, "fare_per_km": 2.00},
        ]
        
        today = date.today()
        
        total_new_trains = 0
        total_new_schedules = 0
        
        for route in routes:
            route_id = route['route_id']
            route_name = route['route_name']
            origin = route['origin_name']
            terminal = route['terminal_name']
            
            missing_trains = 10 - route_train_counts[route_id]
            
            if missing_trains > 0:
                print(f"Adding {missing_trains} trains to Route {route_id} ({route_name})")
                for i in range(missing_trains):
                    # Generate a random 5 digit train number
                    t_num = str(random.randint(10000, 99999))
                    t_name = f"{origin}-{terminal} Express {i+1}"
                    
                    try:
                        train_id = AdminService.create_train(
                            train_number=t_num,
                            train_name=t_name,
                            route_id=route_id,
                            coach_classes=coach_classes
                        )
                        total_new_trains += 1
                        
                        # Generate schedules for this train for the next 90 days
                        for d in range(90):
                            current_date = today + timedelta(days=d)
                            dep_time = f"{random.randint(5, 23):02d}:{random.choice(['00', '15', '30', '45'])}:00"
                            try:
                                AdminService.create_schedule(train_id, current_date.strftime('%Y-%m-%d'), dep_time)
                                total_new_schedules += 1
                            except ValueError:
                                pass
                                
                    except Exception as e:
                        print(f"Failed to create train {t_num}: {e}")
                        
        print(f"Added {total_new_trains} new trains and {total_new_schedules} new schedules.")

if __name__ == '__main__':
    run_seed()
