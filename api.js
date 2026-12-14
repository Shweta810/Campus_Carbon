import axios from "axios";

const api = axios.create({
  baseURL: "http://127.0.0.1:8000",
  headers: {
    "Content-Type": "application/json",
  },
});

export const fetchHealth = () => api.get("/health");
export const fetchZones = () => api.get("/zones");
export const createZone = (data) => api.post("/zones", data);

export const fetchActivities = (params = {}) => api.get("/activities", { params });
export const createActivity = (data) => api.post("/activities", data);
export const deleteActivity = (id) => api.delete(`/activities/${id}`);

export const fetchSummary = () => api.get("/analytics/summary");
export const fetchRecommendations = () => api.get("/recommendations");

export const fetchInitiatives = () => api.get("/initiatives");
export const createInitiative = (data) => api.post("/initiatives", data);
export const updateInitiativeStatus = (id, status) =>
  api.patch(`/initiatives/${id}`, { status });
export const deleteInitiative = (id) => api.delete(`/initiatives/${id}`);

export default api;