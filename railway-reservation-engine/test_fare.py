from app import create_app
from app.extensions import db
from sqlalchemy import text
import pprint

app = create_app()
with app.app_context():
    res = db.session.execute(text("SELECT t.train_name, cc.class_name, cc.total_seats, cc.fare_per_km FROM trains t JOIN coach_classes cc ON t.train_id = cc.train_id LIMIT 10")).fetchall()
    print("Classes in DB:", res)

    # test search
    from app.services.availability_engine import AvailabilityEngine
    print("Search Res:")
    try:
        r = AvailabilityEngine.search_trains(1, 2, '2026-03-10')
        for row in r:
            print(f"{row['class_name']}: fare={row['fare']} available={row['available_seats']} total={row['total_seats']}")
    except BaseException as e:
        print("ERR", e)

