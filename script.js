
async function searchAttractions() {

    const response = await fetch("/attractions", {
        method: "POST"
    });

    const attractions = await response.json();

    const resultsBox = document.getElementById("results");

    resultsBox.innerHTML = "<h2>Top Attractions</h2>";

    if (!response.ok) {
        resultsBox.innerHTML += `<p>${attractions.error}</p>`;
        return;
    }

    if (!attractions.length) {
        resultsBox.innerHTML += "<p>No attractions found.</p>";
        return;
    }

    attractions.forEach(location => {
        resultsBox.innerHTML += `<p>${location}</p>`;
    });
}
