import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    # Default: http://127.0.0.1:5000
    app.run(
        host="127.0.0.1",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_ENV", "development") == "development",
    )