import random
from datetime import date, timedelta
from app import create_app
from app.extensions import db
from sqlalchemy import text
from app.services.booking_service import BookingService
from app.services.availability_engine import AvailabilityEngine

app = create_app()

def populate_realistic_bookings():
    with app.app_context():
        today = date.today()
        next_week = today + timedelta(days=7)
        
        # Get active schedules in the upcoming 7 days
        schedules = db.session.execute(
            text("""
                SELECT s.schedule_id, s.train_id, t.route_id 
                FROM schedules s
                JOIN trains t ON t.train_id = s.train_id
                WHERE s.departure_date >= :today AND s.departure_date <= :next_week
                AND s.status = 'Active'
                LIMIT 50
            """),
            {"today": today.strftime('%Y-%m-%d'), "next_week": next_week.strftime('%Y-%m-%d')}
        ).fetchall()
        
        print(f"Targeting {len(schedules)} schedules for realistic activity...")
        
        total_bookings = 0
        total_waitlist = 0
        
        for sched in schedules:
            schedule_id = sched[0]
            train_id = sched[1]
            route_id = sched[2]
            
            # Fetch endpoints for this route (Origin and destination stops)
            stops = db.session.execute(
                text("SELECT stop_id, stop_sequence FROM route_stops WHERE route_id = :route_id ORDER BY stop_sequence ASC"),
                {"route_id": route_id}
            ).fetchall()
            
            if len(stops) < 2: continue
            
            # Use fixed endpoints to simplify
            source_stop_id = stops[0][0]
            dest_stop_id = stops[-1][0]
            
            # Fetch coach classes for this train
            classes = db.session.execute(
                text("SELECT class_id, total_seats FROM coach_classes WHERE train_id = :train_id"),
                {"train_id": train_id}
            ).fetchall()
            
            for cls in classes:
                class_id = cls[0]
                total_seats = cls[1]
                
                # Determine how "hot" this class is (guaranteed heavily loaded to ensure Waitlisting)
                target_fill_pct = random.uniform(1.1, 1.4)
                    
                target_bookings_total = int(total_seats * target_fill_pct)
                
                # Current seat map
                seats = AvailabilityEngine.get_seat_map(schedule_id, class_id)
                available_seats = [s['seat_id'] for s in seats if s['seat_status'] == 'Available']
                
                count = 0
                while count < target_bookings_total:
                    # Book in batches of 1 to 4 passengers
                    batch_size = random.randint(1, 4)
                    
                    passengers = []
                    for _ in range(batch_size):
                        passengers.append({
                            "passenger_name": "Auto Passenger", 
                            "age": random.randint(18, 65), 
                            "gender": random.choice(["M", "F"])
                        })
                        
                    requested_seats = []
                    if len(available_seats) >= batch_size:
                        requested_seats = [available_seats.pop() for _ in range(batch_size)]
                    elif len(available_seats) > 0:
                        # Grab whatever is left
                        batch_size = len(available_seats)
                        requested_seats = [available_seats.pop() for _ in range(batch_size)]
                        passengers = passengers[:batch_size]
                    
                    # If we ran out of seats but still want to book, it goes to waitlist
                    # The BookingService handles waitlisting internally!
                    
                    try:
                        res = BookingService.create_booking(
                            user_id=random.choice([2,3,4,5]), 
                            schedule_id=schedule_id,
                            class_id=class_id,
                            source_stop_id=source_stop_id,
                            dest_stop_id=dest_stop_id,
                            passengers=passengers,
                            seat_ids=requested_seats
                        )
                        
                        if res["status"] == "Waitlisted":
                            total_waitlist += 1
                        else:
                            total_bookings += 1
                            
                    except Exception as e:
                        print("Error creating booking:", e)
                        
                    count += batch_size
                    
        print(f"Successfully simulated {total_bookings} confirmed bookings and {total_waitlist} waitlisted queues!")

if __name__ == '__main__':
    populate_realistic_bookings()
