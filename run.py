import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Debug hanya menyala bila FLASK_DEBUG=1 (lihat .env.example)
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")