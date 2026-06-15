// Handle crop price prediction
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("predictForm");
  const resultsBody = document.getElementById("results-body");
  const ctx = document.getElementById("priceChart").getContext("2d");
  let priceChart;

  form.addEventListener("submit", async function (e) {
    e.preventDefault();

    document.getElementById("loadingMsg").style.display = "block";
    const formData = new FormData(form);

    const response = await fetch("/predict", {
      method: "POST",
      body: formData,
    });
    const data = await response.json();

    document.getElementById("loadingMsg").style.display = "none";

    if (data.error) {
      alert(data.error);
      return;
    }

    resultsBody.innerHTML = "";

    const labels = [];
    const prices = [];

    data.results.forEach((item) => {
      const row = `<tr><td>${item.month}</td><td>${item.price}</td></tr>`;
      resultsBody.insertAdjacentHTML("beforeend", row);
      labels.push(item.month);
      prices.push(item.price);
    });

    if (priceChart) priceChart.destroy();

    priceChart = new Chart(ctx, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: `Predicted Prices (${data.commodity})`,
            data: prices,
            borderColor: "green",
            backgroundColor: "rgba(0,128,0,0.1)",
            tension: 0.3,
            fill: true,
          },
        ],
      },
      options: {
        responsive: true,
        scales: {
          x: { title: { display: true, text: "Month" } },
          y: { title: { display: true, text: "Predicted WPI" } },
        },
      },
    });
  });
});
