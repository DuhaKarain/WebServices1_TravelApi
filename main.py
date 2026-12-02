
import os
import requests
from flask import Flask, request, session, render_template

app = Flask(__name__)

# Secret key used to keep session data between requests
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-secret-key")

API_KEY = os.getenv("IPSTACK_API_KEY", "f63085c38854221dca28b3308ef5c5a7")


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
            "country_code": data.get("country_code")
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
            # We converted the List into a Dictionary.
            currency_data = { currency["code"]: currency
                for currency in currencies
            }
        # If `currencies` is not of type `List`, we assume it is a `Dictionary`.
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


# --------------------------------------------------
# Home Route
# --------------------------------------------------

# The page accepts two types of HTTP requests.
@app.route("/", methods=["GET", "POST"])
def home():

    # Get user location from session if already available
    location = session.get("user_location")

    # Detect user location only when it is not already stored
    if not location:
        location = get_user_location()

        if location:
            session["user_location"] = location

    # Detect user currency
    user_currency = None

    if location and location.get("country_code"):
        user_currency = get_country_currency(location["country_code"])

        if user_currency:
            session["user_currency"] = user_currency

    # Restore destination information from session
    destination = session.get("destination", "")
    destination_country = session.get("destination_country")
    destination_currency = session.get("destination_currency")

    conversion = None
    destination_error = None
    currency_error = None

    if request.method == "POST":

        #Identifying the button pressed by the user
        action = request.form.get("action")

        # Handle destination search
        if action == "destination":

            destination = request.form.get("destination", "").strip()

            # Clear previous destination information
            session.pop("destination", None)
            session.pop("destination_country", None)
            session.pop("destination_currency", None)

            destination_country = None
            destination_currency = None

            if not destination:
                destination_error = "Please select a destination country."

            else:
                # Get the destination country
                destination_country = get_destination_country(destination)

                if destination_country and destination_country.get("code"):

                    # Get the destination currency using its country code
                    destination_currency = get_country_currency(
                        destination_country["code"]
                    )

                    if destination_currency:

                        # Save destination information for the next request
                        session["destination"] = destination
                        session["destination_country"] = destination_country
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

        # Handle currency conversion
        elif action == "convert":

            try:
                amount = float(request.form.get("amount", ""))

                if amount <= 0:
                    currency_error = "Please enter an amount greater than zero."

                elif not user_currency:
                    currency_error = (
                        "Unable to detect your current currency."
                    )

                elif not destination_currency:
                    currency_error = (
                        "Please select your destination country first."
                    )

                else:
                    # Convert automatically between the detected currencies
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
                currency_error = "Please enter a valid amount."

    return render_template(
        "UI.html",
        location=location,
        user_currency=user_currency,
        destination=destination,
        destination_country=destination_country,
        destination_currency=destination_currency,
        conversion=conversion,
        destination_error=destination_error,
        currency_error=currency_error
    )


# --------------------------------------------------
# Run Flask Application
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
