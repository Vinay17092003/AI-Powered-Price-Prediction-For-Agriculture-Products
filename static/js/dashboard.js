let chart;

document.getElementById("predictBtn").addEventListener("click", async () => {
    const commodity = document.getElementById("commoditySelect").value;
    const monthsAhead = document.getElementById("monthsAhead").value;

    const response = await fetch(`/api/predict?commodity=${commodity}&months_ahead=${monthsAhead}`);
    const data = await response.json();

    updateChart(data);
    updateTable(data);
});

function updateChart(data) {
    const ctx = document.getElementById("priceChart").getContext("2d");

    const labels = data.map(d => d.month);
    const values = data.map(d => d.predicted_price);

    if (chart) chart.destroy();
    chart = new Chart(ctx, {
        type: "line",
        data: {
            labels: labels,
            datasets: [{
                label: "Predicted Price (WPI)",
                data: values,
                fill: false,
                borderColor: "#16a34a",
                backgroundColor: "#16a34a",
                tension: 0.2,
                pointRadius: 4,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: true, position: 'top' }
            },
            scales: {
                y: { beginAtZero: false, title: { display: true, text: "WPI" } },
                x: { title: { display: true, text: "Month" } }
            }
        }
    });
}

function updateTable(data) {
    const tbody = document.getElementById("predictionTableBody");
    tbody.innerHTML = "";

    data.forEach(row => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td class="border px-4 py-2">${row.month}</td>
            <td class="border px-4 py-2 font-semibold text-green-700">${row.predicted_price.toFixed(2)}</td>
        `;
        tbody.appendChild(tr);
    });
}
