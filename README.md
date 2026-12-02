# Travel API

This repository contains the first project for the web services course, a combination of multiple  APIs that help calculate currency conversion and information and travel guidance provided the traveler's destination.

Travel Assistant API Web Services Course
with Professor Ahmad Hamo
By Duha Karain 1230035, Baraa Far 1231102, and Misk Mashahra 1231150

This application combines several APIs, including IPify, IPstack, Countries.dev, Open-Meteo, Frankfurter, and OpenTripMap. 
The application takes a destination country as input. Firstly, the IPify API retrieves the user's public IP address, which is then used by the IPstack API to identify the user's current location, including the country and geographical coordinates. Using this information, the Open-Meteo API retrieves the weather conditions of the user's current location. The Countries.dev API validates the selected destination country and retrieves its country code, while the Open-Meteo Geocoding API provides the destination's geographical coordinates. These coordinates are used by Open-Meteo to retrieve the destination's weather conditions, allowing the application to compare the weather of both locations. The application also calculates the geographical distance between the user's current location and the destination. Additionally, Countries.dev identifies the currencies of both countries, while the Frankfurter API retrieves exchange rates and performs currency conversion. Finally, up to five tourist attractions are returned using OpenTripMap to provide travelers with information about places to visit at their destination.
