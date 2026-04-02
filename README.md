# Railway Reservation Engine

A fully functional, robust Railway Reservation System backend and passenger portal built on Flask, Python, and MySQL. This engine acts as a unified management layer for train scheduling, realistic dynamic seat availability mappings, scalable waitlisting mechanics, pricing configuration per kilometer, and an interactive front-end booking system.

## 🌟 Features

- **Passenger Portal**: Real-time train search algorithms, visual seat allocations, and automatic ticketing workflows.
- **Waitlist Logic**: Built-in capacity exhaustion handling—passengers fallback to queues when confirmed ceilings are hit, automatically promoting upon organic cancellations.
- **Agentic Algorithms**: Intelligent dynamic fare generators calculating journey rates exactly by route-distance logic (`Fare_per_km * distance_between_stops`).
- **Admin Dashboard**: System control center monitoring revenue breakdowns, active schedule loading, occupancy metrics, and infrastructure seating assignments.
- **Robust Schema**: Advanced relational database (MySQL) heavily preventing ghost capacity mismatches using constrained unique sub-queries to secure seat reservations securely.

## ⚙️ Prerequisites

Before you begin, ensure you have met the following requirements:
* **Python** 3.9 or higher natively installed.
* **MySQL Server** installed and running on default port `3306`. (Alternatively, MariaDB).

## 🚀 Installation & Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/Vaibhav2005-r/Internship.git
   cd Internship/railway-reservation-engine
   ```

2. **Create a virtual environment & install dependencies**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   pip install -r requirements.txt
   ```

3. **Database Configuration**
   Ensure your local MySQL service has a database created for the engine, and a valid user. By default, the application configures itself to look for:
   - **Host**: `localhost:3306`
   - **Database**: `railway_engine`
   - **User**: `railway_user`
   - **Password**: `Railway@123`

   If you haven't created these, you can open a MySQL shell (`mysql -u root -p`) and initialize it:
   ```sql
   CREATE DATABASE railway_engine;
   CREATE USER 'railway_user'@'localhost' IDENTIFIED BY 'Railway@123';
   GRANT ALL PRIVILEGES ON railway_engine.* TO 'railway_user'@'localhost';
   FLUSH PRIVILEGES;
   ```

4. **Initialize Database Schemas**
   Apply the foundation schemas into the blank database:
   ```bash
   mysql -u railway_user -p railway_engine < app/db/sql/schema.sql
   mysql -u railway_user -p railway_engine < app/db/sql/seeders/seed.sql
   ```
   *(Enter `Railway@123` when prompted for the password).*

## 💻 Running the Application

Start the Flask application server locally:

```bash
python run.py
```
*The app defaults to launching forcefully in Debug mode at `http://127.0.0.1:5000`.*

## 🧪 Default Users & Testing

To test out both sides of the systems, authentications have been globally seeded into the application for immediate testing. 

* **Default Admin Account**:
  * Email: `admin@railway.in`
  * Password: `password123`

* **Default Passenger Accounts**: 
  * Email: `rahul@example.com` | `priya@example.com`
  * Password: `password123`

*(Alternatively, you can register fresh accounts from the Homepage natively).*

## 📖 Test Suites

The backend supports rigid property-based integrity testing driven automatically by `Hypothesis` and `PyTest`. 
You can run the entire isolation layer seamlessly without connecting to a live SQL structure since it falls back into a mocked in-memory SQLite state dynamically.

```bash
pytest tests/
```
