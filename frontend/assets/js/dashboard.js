const API_BASE = "/api";
const token = sessionStorage.getItem("ft02_token");
const errorElement = document.getElementById("error-message");
const activityBody = document.getElementById("activity-body");
function showError(message) {
    errorElement.textContent = message;
    errorElement.classList.remove("hidden");
}
function hideError() {
    errorElement.textContent = "";
    errorElement.classList.add("hidden");
}
async function apiRequest(endpoint) {
    const response = await fetch(API_BASE + endpoint, {
        method: "GET",
        headers: {
            "Authorization": `Bearer ${token}`,
            "Content-Type": "application/json"
        }
    });
    if (response.status === 401 || response.status === 403) {
        sessionStorage.removeItem("ft02_token");
        window.location.replace("/frontend/index.html");
        throw new Error("Your session expired. Please login again.");
    }

    if (!response.ok) {
        throw new Error(`API request failed (${response.status}).`);
    }

    return response.json();
}

function updateStatistics(data) {
    document.getElementById("total-scans").textContent = data.total_scans ?? 0;
    document.getElementById("high-scans").textContent = data.high_risk_scans ?? 0;
    document.getElementById("medium-scans").textContent = data.medium_risk_scans ?? 0;
    document.getElementById("low-scans").textContent = data.low_risk_scans ?? 0;
    document.getElementById("chart-total").textContent = data.total_scans ?? 0;

    const distribution = data.risk_distribution || {};
    const high = Number(distribution.high) || 0;
    const medium = Number(distribution.medium) || 0;
    const low = Number(distribution.low) || 0;

    document.getElementById("high-percent").textContent = `${high}%`;
    document.getElementById("medium-percent").textContent = `${medium}%`;
    document.getElementById("low-percent").textContent = `${low}%`;

    document.getElementById("risk-chart").style.background = `conic-gradient(
        #ff626f 0% ${high}%,
        #f5ad48 ${high}% ${high + medium}%,
        #39d69b ${high + medium}% ${high + medium + low}%,
        #263448 ${high + medium + low}% 100%
    )`;
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

function formatDate(value) {
    if (!value) return "—";

    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? "—" : date.toLocaleString();
}

function renderActivity(scans) {
    const records = Array.isArray(scans) ? scans : [];

    document.getElementById("activity-count").textContent =
        `${records.length} records`;

    if (records.length === 0) {
        activityBody.innerHTML = `
            <tr><td colspan="5" class="empty-state">
                No scan history yet. Your future analyses will appear here.
            </td></tr>`;
        return;
    }

    activityBody.innerHTML = records.map(scan => {
        const level = String(scan.risk_level || "Unknown");
        const normalizedLevel = level.toLowerCase();
        const riskClass = ["high", "medium", "low"].includes(normalizedLevel)
            ? `risk-${normalizedLevel}` : "";

        const score = scan.risk_score == null
            ? "—" : `${escapeHTML(scan.risk_score)}/100`;

        return `
            <tr>
                <td>${escapeHTML(scan.input_type || "—")}</td>
                <td>${escapeHTML(scan.scam_type || "Unclassified")}</td>
                <td>${score}</td>
                <td><span class="risk-badge ${riskClass}">${escapeHTML(level)}</span></td>
                <td>${escapeHTML(formatDate(scan.created_at))}</td>
            </tr>`;
    }).join("");
}

async function loadDashboard() {
    hideError();

    try {
        const [stats, recent] = await Promise.all([
            apiRequest("/dashboard/stats"),
            apiRequest("/dashboard/recent?limit=10")
        ]);

        updateStatistics(stats);
        renderActivity(recent);
    } catch (error) {
        showError(error.message || "Unable to load dashboard data.");

        activityBody.innerHTML = `
            <tr><td colspan="5" class="empty-state">
                Unable to load scan history.
            </td></tr>`;
    }
}

document.getElementById("refresh-btn").addEventListener("click", loadDashboard);

if (token) {
    loadDashboard();
}