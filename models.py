from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class WeatherQuery(db.Model):
    __tablename__ = "weather_queries"
    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(120), nullable=True)
    raw_location_input = db.Column(db.String(255), nullable=False)
    location_name = db.Column(db.String(255), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    start_date = db.Column(db.String(10), nullable=False)  # YYYY-MM-DD
    end_date = db.Column(db.String(10), nullable=False)    # YYYY-MM-DD
    unit = db.Column(db.String(8), default="fahrenheit")   # or "celsius"
    api_source = db.Column(db.String(120), default="open-meteo")
    fetched_json = db.Column(db.Text, nullable=True)       # stored response (daily temps)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self, with_data=True):
        base = {
            "id": self.id,
            "user_name": self.user_name,
            "raw_location_input": self.raw_location_input,
            "location_name": self.location_name,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "unit": self.unit,
            "api_source": self.api_source,
            "created_at": self.created_at.isoformat()
        }
        if with_data:
            base["fetched_json"] = self.fetched_json
        return base
