const apiKey = "YOUR_API_KEY"; 
const url = `https://api.openweathermap.org/data/2.5/weather?lat=${lat}&lon=${lon}&units=metric&appid=${apiKey}`;

const response = await fetch(url);
const weather = await response.json();

console.log(weather);
// You can extract temperature, humidity, wind speed, etc.
