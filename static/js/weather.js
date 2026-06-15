// ================================
// 🌦️ 5-Day Weather Forecast Display
// ================================
async function fetchWeatherData(lat, lon) {
  const apiKey = "6b70a7ca029f05ca169c117dc4f458cd";
  const url = `https://api.openweathermap.org/data/2.5/forecast?lat=${lat}&lon=${lon}&units=metric&appid=${apiKey}`;
  const response = await fetch(url);
  return await response.json();
}

function displayWeatherCards(data) {
  const weatherContainer = document.getElementById("weather-forecast");
  weatherContainer.innerHTML = "";

  const groupedDays = {};

  // Group forecasts by day
  data.list.forEach((entry) => {
    const date = new Date(entry.dt * 1000);
    const day = date.toLocaleDateString("en-US", { weekday: "short" });
    if (!groupedDays[day]) groupedDays[day] = [];
    groupedDays[day].push(entry);
  });

  // Extract daily average temperature and humidity
  const days = Object.keys(groupedDays).slice(0, 6);
  days.forEach((day) => {
    const entries = groupedDays[day];
    const avgTemp = (
      entries.reduce((sum, e) => sum + e.main.temp, 0) / entries.length
    ).toFixed(1);
    const avgHumidity = (
      entries.reduce((sum, e) => sum + e.main.humidity, 0) / entries.length
    ).toFixed(0);
    const condition = entries[0].weather[0].main.toLowerCase();

    let emoji = "🌤️";
    if (condition.includes("rain")) emoji = "🌧️";
    else if (condition.includes("cloud")) emoji = "☁️";
    else if (condition.includes("clear")) emoji = "☀️";

    const card = `
      <div class="weather-day">
        <div class="weather-header">
          <span class="day-name">${day}</span>
          <span class="weather-emoji">${emoji}</span>
        </div>
        <div class="weather-values">
          <span class="temp">🌡️ ${avgTemp}°C</span>
          <span class="humidity">💧 ${avgHumidity}%</span>
        </div>
      </div>`;
    weatherContainer.insertAdjacentHTML("beforeend", card);
  });
}

function initWeather() {
  if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(async (position) => {
      const lat = position.coords.latitude;
      const lon = position.coords.longitude;

      try {
        const data = await fetchWeatherData(lat, lon);
        displayWeatherCards(data);
      } catch (error) {
        console.error("Weather Fetch Error:", error);
        document.getElementById("weather-forecast").innerHTML =
          "<p>Weather data unavailable ❌</p>";
      }
    });
  } else {
    alert("Geolocation not supported by your browser!");
  }
}

document.addEventListener("DOMContentLoaded", initWeather);
