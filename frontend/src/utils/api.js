const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function fetchJSON(path) {
  const res = await fetch(`${API_URL}${path}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  summary: () => fetchJSON("/api/summary"),
  sites: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return fetchJSON(`/api/sites?${qs}`);
  },
  site: (id) => fetchJSON(`/api/sites/${id}`),
  telemetry: (id) => fetchJSON(`/api/sites/${id}/telemetry`),
  riskDistribution: () => fetchJSON("/api/risk-distribution"),
  alerts: () => fetchJSON("/api/alerts"),
  mapData: () => fetchJSON("/api/map-data"),
};
