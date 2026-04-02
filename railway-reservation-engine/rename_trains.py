import random
from app import create_app
from app.extensions import db
from sqlalchemy import text

app = create_app()

prefixes = [
    "Duronto", "Shatabdi", "Rajdhani", "Garib Rath", "Sampark Kranti", 
    "Jan Shatabdi", "Vande Bharat", "Tejas", "Intercity", "Superfast", 
    "Humsafar", "Mahamana", "Antyodaya", "Suvidha", "Yuva", 
    "Kavi Guru", "Vivek", "Mail", "Passenger", "Express"
]

def run_rename():
    with app.app_context():
        # Get all trains that look like "Origin-Terminal Express X"
        trains = db.session.execute(
            text("SELECT train_id, train_name FROM trains WHERE train_name LIKE '% Express %'")
        ).fetchall()
        
        updated_count = 0
        for t in trains:
            train_id = t[0]
            old_name = t[1]
            
            # The old name format is "Delhi-Chennai Mail Express 1" or "Delhi-Goa Superfast Express 2"
            # It starts with the city names. Let's just generate a completely realistic name based on the route.
            # E.g., "Delhi-Chennai Duronto Express"
            
            parts = old_name.split(' Express')
            if len(parts) > 1:
                base_route = parts[0]
                # E.g. "Delhi-Chennai Mail". We will extract the cities.
                # "Delhi-Chennai Mail" -> "Delhi-Chennai"
                if " " in base_route:
                    base_route = base_route.split(" ")[0]
                
                random_type = random.choice(prefixes)
                
                # Make sure "Express" is not duplicated if type is not "Passenger" or "Mail" or "Express" itself
                if random_type not in ["Exp", "Mail", "Passenger", "Express"]:
                    new_name = f"{base_route} {random_type} Express"
                else:
                    new_name = f"{base_route} {random_type}"
                    
                db.session.execute(
                    text("UPDATE trains SET train_name = :new_name WHERE train_id = :train_id"),
                    {"new_name": new_name, "train_id": train_id}
                )
                updated_count += 1
                
        db.session.commit()
        print(f"Renamed {updated_count} trains to realistic names.")

if __name__ == '__main__':
    run_rename()
