
from flask import Flask, render_template
import requests
import math

app = Flask(__name__)


# Get weather from Open-Meteo API
def get_weather(latitude, longitude):

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "apparent_temperature,"
            "wind_speed_10m,"
            "weather_code"
        ),
        "timezone": "auto"
    }

    response = requests.get(
        url, params=params, timeout=10
    )

    response.raise_for_status()

    return response.json()["current"]


# Calculate distance between two locations
def calculate_distance(lat1, lon1, lat2, lon2):

    R = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    a = max(0, min(1, a))

    c = 2 * math.asin(math.sqrt(a))

    return round(R * c, 2)


@app.route("/")
def home():

    # Current location (Temporary)
    current_city = "Amman, Jordan"
    current_latitude = 31.9539
    current_longitude = 35.9106

    # Selected destination (Temporary)
    destination_city = "Paris, France"
    destination_latitude = 48.8566
    destination_longitude = 2.3522

    # Get current location weather
    current_weather = get_weather(
        current_latitude,
        current_longitude
    )

    # Get destination weather
    destination_weather = get_weather(
        destination_latitude,
        destination_longitude
    )

    # Calculate distance
    distance = calculate_distance(
        current_latitude,
        current_longitude,
        destination_latitude,
        destination_longitude
    )

    return render_template(
        "index.html",
        current_city=current_city,
        destination_city=destination_city,
        current_weather=current_weather,
        destination_weather=destination_weather,
        distance=distance
    )


if __name__ == "__main__":
    app.run(debug=True)
