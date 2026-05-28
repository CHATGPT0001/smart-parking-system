// ==============================
// 圖表初始化
// ==============================
const ctx = document.getElementById("occupancyChart").getContext("2d");
const chart = new Chart(ctx, {
    type: "line",
    data: {
        labels: [],
        datasets: [
            {
                label: "車位 A 占用率 (%)",
                data: [],
                borderColor: "#f97316",
                backgroundColor: "rgba(249,115,22,0.12)",
                tension: 0.4,
                fill: true,
                pointRadius: 4,
                pointBackgroundColor: "#f97316"
            },
            {
                label: "車位 B 占用率 (%)",
                data: [],
                borderColor: "#3b82f6",
                backgroundColor: "rgba(59,130,246,0.12)",
                tension: 0.4,
                fill: true,
                pointRadius: 4,
                pointBackgroundColor: "#3b82f6"
            }
        ]
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                labels: { color: "#ccc", font: { size: 13 } }
            }
        },
        scales: {
            x: {
                ticks: { color: "#999" },
                grid:  { color: "rgba(255,255,255,0.05)" }
            },
            y: {
                min: 0, max: 100,
                ticks: {
                    color: "#999",
                    callback: v => v + "%"
                },
                grid: { color: "rgba(255,255,255,0.05)" }
            }
        }
    }
});

// ==============================
// 更新 LED 視覺（模擬實體 LED）
// ==============================
function updateLedUI(slot, status) {
    const s = slot.toLowerCase();
    const green = document.getElementById(`led-${s}-green`);
    const red   = document.getElementById(`led-${s}-red`);

    if (status === "occupied") {
        green.classList.remove("on");
        red.classList.add("on");
    } else {
        green.classList.add("on");
        red.classList.remove("on");
    }
}

// ==============================
// 更新車位卡片
// ==============================
function updateSlotCard(slotId, slotData) {
    const card   = document.getElementById(`slot-${slotId}`);
    const stText = document.getElementById(`status-${slotId.toLowerCase()}`);
    const distEl = document.getElementById(`dist-${slotId.toLowerCase()}`);
    const timeEl = document.getElementById(`time-${slotId.toLowerCase()}`);

    card.classList.remove("empty", "occupied");

    if (slotData.status === "occupied") {
        card.classList.add("occupied");
        stText.textContent = "已占用";
    } else {
        card.classList.add("empty");
        stText.textContent = "空位";
    }

    distEl.textContent = slotData.distance + " cm";
    timeEl.textContent = slotData.time;

    updateLedUI(slotId, slotData.status);
}

// ==============================
// 載入即時狀態
// ==============================
async function loadStatus() {
    try {
        const res  = await fetch("/status");
        const data = await res.json();

        let available = 0;
        const slots = ["A", "B"];

        slots.forEach(s => {
            if (data[s]) {
                updateSlotCard(s, data[s]);
                if (data[s].status === "empty") available++;
            }
        });

        // 剩餘車位數
        document.getElementById("available").textContent = available;

        // 最後更新時間
        const now = new Date();
        document.getElementById("last-update").textContent =
            now.toLocaleTimeString("zh-TW");

    } catch (e) {
        console.warn("loadStatus error:", e);
    }
}

// ==============================
// 載入歷史紀錄
// ==============================
async function loadLogs() {
    try {
        const res  = await fetch("/logs");
        const logs = await res.json();
        const tbody = document.getElementById("log-table");
        tbody.innerHTML = "";

        logs.forEach(row => {
            const statusLabel = row[2] === "occupied"
                ? '<span class="tag occupied-tag">已占用</span>'
                : '<span class="tag empty-tag">空位</span>';

            tbody.innerHTML += `
                <tr>
                    <td>${row[0]}</td>
                    <td>${row[1]}</td>
                    <td>${statusLabel}</td>
                    <td>${row[3]} cm</td>
                    <td>${row[4]}</td>
                </tr>`;
        });
    } catch (e) {
        console.warn("loadLogs error:", e);
    }
}

// ==============================
// 載入趨勢圖資料
// ==============================
async function loadAnalytics() {
    try {
        const res  = await fetch("/analytics");
        const data = await res.json();

        if (!data.length) return;

        chart.data.labels            = data.map(d => d.hour);
        chart.data.datasets[0].data  = data.map(d => d.A ?? null);
        chart.data.datasets[1].data  = data.map(d => d.B ?? null);
        chart.update();
    } catch (e) {
        console.warn("loadAnalytics error:", e);
    }
}

// ==============================
// 定時刷新
// ==============================
function refresh() {
    loadStatus();
    loadLogs();
}

// 每秒更新狀態 + 紀錄
setInterval(refresh, 1000);

// 每 30 秒更新一次圖表（資料量不用那麼頻繁）
setInterval(loadAnalytics, 30000);

// 初次載入
refresh();
loadAnalytics();