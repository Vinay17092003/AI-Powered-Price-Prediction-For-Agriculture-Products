fetch("/get-history")
    .then(res => res.json())
    .then(data => {
        let rows = "";
        data.forEach(h => {
            rows += `
                <tr class="border-b hover:bg-gray-50">
                    <td class="py-4 px-6">${h.name}</td>
                    <td class="py-4 px-6">${h.email}</td>
                    <td class="py-4 px-6">${h.crop}</td>
                    <td class="py-4 px-6">${h.date}</td>
                </tr>
            `;
        });

        document.getElementById("history-table").innerHTML = rows;
    });
