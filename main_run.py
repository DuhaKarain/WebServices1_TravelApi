import os
from dotenv import load_dotenv
import requests, math
from flask import Flask, request, session, render_template, jsonify, send_from_directory
import requests

app = Flask(__name__)

# Secret key used to keep session data between requests

load_dotenv()

OPENTRIPMAP_API_KEY = os.getenv("OPENTRIPMAP_API_KEY")

app.secret_key = os.getenv("FLASK_SECRET_KEY")

API_KEY = os.getenv("IPSTACK_API_KEY")


# --------------------------------------------------
# Get User Location using IPstack
# --------------------------------------------------

def get_user_location():
    # Get the public IP address of the machine running this application
    try:
        # sede request to have ip_response (if no answer come in 10s it well stop)
        ip_response = requests.get("https://api.ipify.org?format=json", timeout=10)

        # status
        ip_response.raise_for_status()

        # We obtained the IP address of the device.
        user_ip = ip_response.json()["ip"]
        print("User IP:", user_ip)

        # Send the IP address to IPstack to retrieve location details
        url = f"https://api.apilayer.net/ipstack/{user_ip}"

        # Using `params` allows the Requests library to automatically add the API key to the query string.
        response = requests.get(url, params={"access_key": API_KEY}, timeout=10)
        response.raise_for_status()

        # We convert the JSON response into a Python dictionary.
        data = response.json()

        # Check whether IPstack returned an error
        if "error" in data or data.get("success") is False:
            return None

        # Extract the country information
        return {
            "ip": user_ip,
            "country": data.get("country_name") or "Unknown",
            "country_code": data.get("country_code"),
            "latitude": data.get("latitude"),
            "longitude": data.get("longitude")
        }

    # Handling Connection Errors
    except (requests.RequestException, KeyError, ValueError) as error:
        print("Location API error:", error)
        return None

# --------------------------------------------------
# Get Currency using REST Countries API
# --------------------------------------------------

def get_country_currency(country_code):
    try:
        # Use Israeli New Shekel as the preferred currency for Palestine
        if country_code.upper() == "PS":
            return {"code": "ILS", "name": "Israeli new shekel", "symbol": "₪"}

        # Send the country code to countries.dev API
        url = f"https://countries.dev/alpha/{country_code.upper()}"

        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()
        currencies = data.get("currencies", [])

        if not currencies:
            return None

        # isinstance is a built-in function in Python that checks the type of a variable.
        if isinstance(currencies, list):
            # We converted the List into a dictionary.
            currency_data = { currency["code"]: currency
                for currency in currencies
            }
        # If currencies is not of type List, we assume it is a dictionary.
        else:
            currency_data = currencies

        #Select currency symbol
        currency_code = list(currency_data.keys())[0]
        #Retrieve currency information
        currency_info = currency_data[currency_code]

        return {
            "code": currency_code,
            "name": currency_info.get("name", "Unknown"),
            "symbol": currency_info.get("symbol", "")
        }

    except (requests.RequestException, KeyError, IndexError, TypeError) as error:
        return None

# --------------------------------------------------
# Get Destination Country using OpenStreetMap
# --------------------------------------------------

def get_destination_country(country_name):
    try:
        url = f"https://countries.dev/name/{country_name}"
        dest_country = country_name

        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()

        # Check whether the country was found
        if not data:
            return None

        # Handle list or dictionary response
        if isinstance(data, list):
            country_data = data[0]
        else:
            country_data = data

        # Extract country information
        return {
            "name": country_data.get("name", country_name),
            "code": country_data.get("alpha2Code", "").upper()
        }

    except (requests.RequestException, KeyError, IndexError, TypeError) as error:
        print("Destination Country API Error:", error)
        return None

# --------------------------------------------------
# Convert Currency using Frankfurter API
# --------------------------------------------------

def convert_currency(amount, from_currency, to_currency):
    try:
        # Handle conversion between the same currencies
        if from_currency.upper() == to_currency.upper():
            return {"amount": amount,
                "converted": round(amount, 2),
                "rate": 1,
                "date": "Same currency"
            }

        # Build the Frankfurter API endpoint
        url = ( f"https://api.frankfurter.dev/v2/rate/"
            f"{from_currency.upper()}/{to_currency.upper()}"
        )

        # Send a GET request to retrieve the exchange rate
        response = requests.get(url, timeout=10)

        # Check if the request was successful
        response.raise_for_status()

        # Convert the response into a Python dictionary
        data = response.json()

        # Get the exchange rate
        rate = data["rate"]

        # Calculate the converted amount
        converted_amount = amount * rate

        # Return the conversion result
        return {
            "amount": amount,
            "converted": round(converted_amount, 2),
            "rate": rate,
            "date": data["date"]
        }

    except (requests.RequestException, KeyError, TypeError, ValueError) as error:
        return None

def get_destination_coordinates(country_name):

        try:
            url = "https://geocoding-api.open-meteo.com/v1/search"

            response = requests.get(
                url,
                params={"name": country_name, "count": 10, "language": "en", "format": "json" },
                timeout=10
            )
            response.raise_for_status()

            data = response.json()
            results = data.get("results", [])

            if not results:
                return None

            return {
                "latitude": results[0]["latitude"],
                "longitude": results[0]["longitude"]
            }

        except (requests.RequestException, KeyError, TypeError, ValueError):
            return None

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


@app.route("/", methods=["GET", "POST"])
def home():

    # -------------------------------------
    # 1. Get current location from session
    # -------------------------------------

    # Always get fresh location data from IP API
    location = session.get("user_location")

    if not location:
        location = get_user_location()

        if location:
            session["user_location"] = location

    # -------------------------------------
    # 2. Detect current currency
    # -------------------------------------

    user_currency = None

    if location and location.get("country_code"):
        user_currency = get_country_currency(
            location["country_code"]
        )

    # -------------------------------------
    # 3. Restore destination information
    # -------------------------------------

    destination = session.get("destination", "")

    destination_country = session.get("destination_country")
    destination_currency = session.get("destination_currency")

    # -------------------------------------
    # 4. Initialize variables
    # -------------------------------------

    current_weather = None
    destination_weather = None

    current_coordinates = None
    destination_coordinates = None

    distance = None
    conversion = None

    destination_error = None
    currency_error = None
    weather_error = None

    # -------------------------------------
    # 5. Handle user requests
    # -------------------------------------

    if request.method == "POST":

        action = request.form.get("action")

        # --------------------------------------
        # A. Handle destination selection
        # --------------------------------------

        if action == "destination":

            destination = request.form.get(
                "destination", ""
            ).strip()

            # Clear previous destination information

            session.pop("destination", None)
            session.pop("destination_country", None)
            session.pop("destination_currency", None)

            destination_country = None
            destination_currency = None

            if not destination:

                destination_error = (
                    "Please select a destination country."
                )

            else:

                # Check whether destination country exists

                destination_country = get_destination_country(
                    destination
                )

                if destination_country and destination_country.get("code"):

                    # Get destination currency

                    destination_currency = get_country_currency(
                        destination_country["code"]
                    )

                    # Save destination information

                    session["destination"] = destination

                    session["destination_country"] = destination_country

                    if destination_currency:
                        session["destination_currency"] = destination_currency

                    else:
                        destination_error = (
                            "The destination was found, but its currency "
                            "could not be detected."
                        )

                else:

                    destination_error = (
                        "Destination country was not found. "
                        "Please check the country name and try again."
                    )

        # --------------------------------------
        # B. Handle currency conversion
        # --------------------------------------

        elif action == "convert":

            try:

                amount = float(
                    request.form.get("amount", "")
                )

                if amount <= 0:

                    currency_error = (
                        "Please enter an amount greater than zero."
                    )

                elif not user_currency:

                    currency_error = (
                        "Unable to detect your current currency."
                    )

                elif not destination_currency:

                    currency_error = (
                        "Please select your destination country first."
                    )

                else:

                    # Convert between current and destination currencies

                    conversion = convert_currency(
                        amount,
                        user_currency["code"],
                        destination_currency["code"]
                    )

                    if not conversion:

                        currency_error = (
                            "Currency conversion failed. "
                            "The selected currency may not be supported."
                        )

            except (ValueError, TypeError):

                currency_error = (
                    "Please enter a valid amount."
                )

    # -------------------------------------
    # 6. Get current location coordinates
    # -------------------------------------

    if location:

     # Try to get coordinates using Open-Meteo
     current_coordinates = get_destination_coordinates(
        location["country"]
     )

     # If Open-Meteo fails, use IPstack coordinates
     if not current_coordinates:

        current_coordinates = {
            "latitude": location.get("latitude"),
            "longitude": location.get("longitude")
        }

        # Check if IPstack coordinates are available
        if (
            current_coordinates["latitude"] is None
            or current_coordinates["longitude"] is None
        ):
            current_coordinates = None

    # -------------------------------------
    # 7. Get destination coordinates
    # -------------------------------------

    if destination_country:

        destination_coordinates = get_destination_coordinates(
            destination_country["name"]
        )

    # ==========================================
    # 8. Get current location weather
    # -------------------------------------
    try:

        if current_coordinates:

            current_weather = get_weather(
                current_coordinates["latitude"],
                current_coordinates["longitude"]
            )

    except (requests.RequestException, KeyError, TypeError, ValueError) as error:

        print("Current weather error:", error)
        weather_error = "Unable to retrieve weather information."

    # -------------------------------------
    # 9. Get destination weather
    # -------------------------------------

    try:

        if destination_coordinates:

            destination_weather = get_weather(
                destination_coordinates["latitude"],
                destination_coordinates["longitude"]
            )

    except (requests.RequestException, KeyError, TypeError, ValueError) as error:

        print("Destination weather error:", error)
        weather_error = "Unable to retrieve destination weather."

    # -------------------------------------
    # 10. Calculate distance
    # -------------------------------------

    if current_coordinates and destination_coordinates:

        distance = calculate_distance(
            current_coordinates["latitude"],
            current_coordinates["longitude"],
            destination_coordinates["latitude"],
            destination_coordinates["longitude"]
        )

    # -------------------------------------
    # 11. Render combined interface
    # -------------------------------------

    return render_template(

        "UI.html",

        # Current location
        location=location,
        current_city=location["country"] if location else None,
        user_currency=user_currency,

        # Destination
        destination=destination,
        destination_country=destination_country,
        destination_city=(
            destination_country["name"]
            if destination_country else None
        ),
        destination_currency=destination_currency,

        # Weather
        current_weather=current_weather,
        destination_weather=destination_weather,

        # Distance
        distance=distance,

        # Currency conversion
        conversion=conversion,

        # Errors
        destination_error=destination_error,
        currency_error=currency_error,
        weather_error=weather_error

    )

 # -------------------------------------
 # Get Tourist Attractions using OpenTripMap API
 # -------------------------------------


url = "https://api.opentripmap.com/0.1/en/places"


def get_top_tourist_attractions(country_name):
    geo_url = f"{url}/geoname"

    geo_params = {
        "name": country_name,
        "apikey": OPENTRIPMAP_API_KEY
    }

    geo_response = requests.get(geo_url, params=geo_params)

    if geo_response.status_code == 200:
        geo_data = geo_response.json()
        lat = geo_data.get("lat")
        lon = geo_data.get("lon")

        places_url = f"{url}/radius"

        places_params = {
            "radius": 50000,
            "lon": lon,
            "lat": lat,
            "kinds": "interesting_places,museums,monuments,cultural,historic,natural",
            "rate": 3,
            "format": "json",
            "limit": 5,
            "apikey": OPENTRIPMAP_API_KEY
        }

        places_response = requests.get(places_url, params=places_params)

        if places_response.status_code == 200:
            places_data = places_response.json()
            return list(dict.fromkeys(place.get("name") for place in places_data))
        return []


# JS part

@app.route("/attractions", methods=["POST"])
def attractions():
    country = session.get("destination")

    if not country:
       return jsonify({"error": "Please select a destination first"}), 400

    result = get_top_tourist_attractions(country)
    return jsonify(result)


@app.route("/script.js")
def javascript():
    return send_from_directory(app.root_path, "script.js")

@app.route("/style.css")
def stylesheet():
    return send_from_directory(app.root_path, "style.css")


# --------------------------------------------------
# Run Flask Application
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)