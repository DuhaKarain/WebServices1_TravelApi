

# this code takes a query with specified country name input and searches the zenserp API
# for the top 5 tourist attractions in that country. It returns the result in a formatted list.

import os
 
from dotenv import load_dotenv 

# ui 
 
import streamlit as st

load_dotenv() 

import requests

url = "https://api.opentripmap.com/0.1/en/places"


def get_top_tourist_attractions(country_name):
    geo_url = f"{url}/geoname"

    geo_params = {
        "name": country_name,
        "apikey": os.getenv("OPENTRIPMAP_API_KEY")
    }

    geo_response = requests.get(geo_url, params=geo_params)

    if geo_response.status_code == 200:
        geo_data = geo_response.json()
        lat = geo_data.get("lat")
        lon = geo_data.get("lon")

        places_url = f"{url}/radius"

        places_params = {
            "radius": 1000,
            "lon": lon,
            "lat": lat,
            "kinds": "interesting_places,museums,monuments,cultural,historic,natural",
            "rate": 3,
            "format": "json",
            "limit": 5,
            "apikey": os.getenv("OPENTRIPMAP_API_KEY")
        }

        places_response = requests.get(places_url, params=places_params)

        if places_response.status_code == 200:
            places_data = places_response.json()
            return list(dict.fromkeys(place.get("name") for place in places_data))
        


country_name = st.text_input("Destination Country")
if country_name:
    st.write(f"{country_name} is a great choice for your next trip! Learn more about {country_name}'s currency, weather, and tourist attractions:")

 
if st.button("Go!", type="primary", width=100):
    response = get_top_tourist_attractions(country_name)
    st.write(f"Check out these tourist attractions in {country_name}:")
    for attraction in response:
        st.markdown(f"- {attraction}")
    
 
 

