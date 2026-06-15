document.addEventListener("DOMContentLoaded", function () {
  const predictBtn = document.getElementById("predictBtn");
  const commoditySelect = document.getElementById("commodity");
  const monthsInput = document.getElementById("months");
  const resultContent = document.getElementById("resultContent");
  const loadingMsg = document.getElementById("loadingMsg");
  const ctx = document.getElementById("priceChart").getContext("2d");
  let chartInstance = null;

  predictBtn.addEventListener("click", async function () {
    const commodity = commoditySelect.value;
    const months_ahead = monthsInput.value;

    if (!commodity) {
      alert("Please select a commodity first.");
      return;
    }

    // Show loading message
    loadingMsg.hidden = false;
    resultContent.innerHTML = "";
    if (chartInstance) chartInstance.destroy();

    try {
      const formData = new FormData();
      formData.append("commodity", commodity);
      formData.append("months_ahead", months_ahead);

      const response = await fetch("/predict", {
        method: "POST",
        body: formData,
      });

      const data = await response.json();
      loadingMsg.hidden = true;

      if (data.error) {
        resultContent.innerHTML = `<div class="error">❌ ${data.error}</div>`;
        return;
      }

      const predictions = data.predictions;
      if (!predictions || predictions.length === 0) {
        resultContent.innerHTML = `<div class="error">⚠️ No predictions returned.</div>`;
        return;
      }

      // Create table
      let tableHTML = `
        <table class="table table-bordered mt-3">
          <thead>
            <tr><th>Month</th><th>Predicted Price (WPI)</th></tr>
          </thead>
          <tbody>
            ${predictions
              .map(
                (p) =>
                  `<tr><td>${p.month}</td><td>${p.predicted_price.toFixed(
                    2
                  )}</td></tr>`
              )
              .join("")}
          </tbody>
        </table>
      `;

      resultContent.innerHTML = `
        <h3>Predicted Price Trends for ${data.commodity}</h3>
        ${tableHTML}
      `;

      // Draw chart
      const labels = predictions.map((p) => p.month);
      const values = predictions.map((p) => p.predicted_price);

      chartInstance = new Chart(ctx, {
        type: "line",
        data: {
          labels: labels,
          datasets: [
            {
              label: "Predicted Price (WPI)",
              data: values,
              borderColor: "rgba(0, 123, 255, 0.9)",
              backgroundColor: "rgba(0, 123, 255, 0.2)",
              fill: true,
              tension: 0.3,
              pointRadius: 4,
            },
          ],
        },
        options: {
          responsive: true,
          plugins: { legend: { display: true } },
          scales: {
            y: {
              beginAtZero: false,
              title: { display: true, text: "WPI" },
            },
            x: {
              title: { display: true, text: "Month" },
            },
          },
        },
      });
    } catch (err) {
      loadingMsg.hidden = true;
      resultContent.innerHTML = `<div class="error">⚠️ Error: ${err.message}</div>`;
    }
  });
});
