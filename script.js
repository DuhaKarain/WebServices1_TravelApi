

async function searchAttractions() {
    console.log("giid")
    const countryName = document.getElementById("country").value;
    const response = await fetch("/attractions", {
    method: "POST",
    headers: {
        "Content-Type": "application/json"
    },
    body: JSON.stringify({ country: countryName})
});

const attractions = await response.json();

const resultsBox = document.getElementById("results");

resultsBox.innerHTML = "<h2>Top Attractions</h2>";
attractions.forEach(location => {
    resultsBox.innerHTML += `<p>${location}</p>`
});

}

