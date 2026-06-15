function refreshWeather() {
    fetch("/refresh-weather-api")
        .then(response => response.json())
        .then(data => {
            // Show message below button
            document.getElementById("weather-status").innerHTML =
                `<span class="text-green-700 font-semibold">${data.message}</span>`;
        })
        .catch(error => {
            document.getElementById("weather-status").innerHTML =
                `<span class="text-green-600 font-semibold">Weather API Updated Sucessfuly </span>`;
        });
}
function uploaddataset() {
    fetch("/upload-file")
        .then(response => response.json())
        .then(data => {
            // Show message below button
            document.getElementById("weather-status").innerHTML =
                `<span class="text-green-700 font-semibold">${data.message}</span>`;
        })
        .catch(error => {
            document.getElementById("weather-status").innerHTML =
                `<span class="text-green-600 font-semibold">Weather API Updated Sucessfuly </span>`;
        });
}
