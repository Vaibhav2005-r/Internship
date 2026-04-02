import random
from datetime import date, timedelta
from app import create_app
from app.extensions import db
from sqlalchemy import text
from app.services.booking_service import BookingService

app = create_app()

def test_waitlist():
    with app.app_context():
        schedule_id = db.session.execute(text("SELECT schedule_id FROM schedules LIMIT 1")).scalar()
        class_id = db.session.execute(text("SELECT class_id, total_seats FROM coach_classes LIMIT 1")).fetchone()[0]
        
        print("Testing waitlist mapping:")
        
        count = 0
        total_waitlist = 0
        
        while count < 80: # Sleeper holds 72 seats
            passengers = [{"passenger_name": "Test WL", "age": 20, "gender": "M"}]
            try:
                # Give a valid seat_id to trick the confirm logic locally, but let the DB block handle Waitlist
                # For waitlisted tickets, seat_ids does not matter (is ignored by BookingService)
                res = BookingService.create_booking(
                    user_id=2, 
                    schedule_id=schedule_id,
                    class_id=class_id,
                    source_stop_id=1,
                    dest_stop_id=2,
                    passengers=passengers,
                    seat_ids=[]
                )
                print(res["status"])
                if res["status"] == "Waitlisted":
                    total_waitlist += 1
            except Exception as e:
                print("Waitlist generation ERR:", e)
                
            count += 1
            
test_waitlist()
