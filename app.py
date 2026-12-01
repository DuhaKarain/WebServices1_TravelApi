from flask import Flask, render_template, request, jsonify, send_from_directory

app = Flask(__name__)

from apis.main import get_top_tourist_attractions

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/attractions", methods=["POST"])
def attractions():
    country = request.json.get("country")
    result = get_top_tourist_attractions(country)
    return jsonify(result)

@app.route("/script.js")
def javascript():
    return send_from_directory(app.root_path, "script.js")

@app.route("/style.css")
def stylesheet():
    return send_from_directory(app.root_path, "style.css")

if __name__ == "__main__":
    app.run(debug=True)