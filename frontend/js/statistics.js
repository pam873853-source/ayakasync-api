const { api, renderError, renderEmpty } = window.Ayaka;
let charts = {};

const destroy = (id) => { if (charts[id]) { charts[id].destroy(); delete charts[id]; } };
const chart = (id, type, labels, values, label) => {
  const canvas = document.getElementById(id);
  if (!canvas || !window.Chart) return;
  destroy(id);
  charts[id] = new Chart(canvas.getContext("2d"), { type, data: { labels, datasets: [{ label, data: values, backgroundColor: "#0a0a0a", borderColor: "#0a0a0a", borderWidth: 1 }] }, options: { responsive: true, maintainAspectRatio: false } });
};

const loadStatistics = async () => {
  try {
    const [overview, series] = await Promise.all([api("/api/statistics/overview"), api("/api/statistics/series")]);
    const data = overview.data || {};
    document.querySelectorAll("[data-admin-stat]").forEach((node) => { node.textContent = data[node.dataset.adminStat] ?? 0; });
    const seriesData = series.data || {};
    chart("requestsPerHour", "line", (seriesData.requests_per_hour || []).map((row) => row.bucket), (seriesData.requests_per_hour || []).map((row) => row.count), "Request per hour");
    chart("requestsPerDay", "bar", (seriesData.requests_per_day || []).map((row) => row.bucket), (seriesData.requests_per_day || []).map((row) => row.count), "Request per day");
    chart("endpointUsage", "bar", (seriesData.endpoint_usage || []).map((row) => row.path), (seriesData.endpoint_usage || []).map((row) => row.count), "Endpoint usage");
    chart("apiKeyUsage", "bar", (seriesData.api_key_usage || []).map((row) => row.key_prefix), (seriesData.api_key_usage || []).map((row) => row.request_count), "API key usage");
    chart("activeUsers", "line", (seriesData.active_users || []).map((row) => row.bucket), (seriesData.active_users || []).map((row) => row.count), "Active users");
  } catch (error) {
    renderError(document.querySelector("[data-statistics-root]"), error.message);
  }
};

document.addEventListener("DOMContentLoaded", () => { loadStatistics(); window.setInterval(loadStatistics, 8000); });
