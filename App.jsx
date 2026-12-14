import React, { useEffect, useState, useCallback } from "react";
import { Leaf, Trash2, RefreshCw } from "lucide-react";
import {
  fetchZones,
  createZone,
  fetchActivities,
  createActivity,
  deleteActivity,
  fetchSummary,
  fetchRecommendations,
  fetchInitiatives,
  createInitiative,
  updateInitiativeStatus,
  deleteInitiative,
} from "./services/api";
import SummaryCards from "./components/SummaryCards";
import EmissionCharts from "./components/EmissionCharts";
import ActivityForm from "./components/ActivityForm";
import RecommendationsPanel from "./components/RecommendationsPanel";

export default function App() {
  const [zones, setZones] = useState([]);
  const [activities, setActivities] = useState([]);
  const [summary, setSummary] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [initiatives, setInitiatives] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAllData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [zRes, aRes, sRes, rRes, iRes] = await Promise.all([
        fetchZones(),
        fetchActivities(),
        fetchSummary(),
        fetchRecommendations(),
        fetchInitiatives(),
      ]);
      setZones(zRes.data);
      setActivities(aRes.data);
      setSummary(sRes.data);
      setRecommendations(rRes.data);
      setInitiatives(iRes.data);
    } catch (err) {
      setError(
        "Unable to reach FastAPI backend at http://127.0.0.1:8000. Ensure Uvicorn is running."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAllData();
  }, [loadAllData]);

  const handleAddActivity = async (payload) => {
    await createActivity(payload);
    await loadAllData();
  };

  const handleDeleteActivity = async (id) => {
    await deleteActivity(id);
    await loadAllData();
  };

  const handleAddZone = async (payload) => {
    await createZone(payload);
    await loadAllData();
  };

  const handleAddInitiative = async (payload) => {
    await createInitiative(payload);
    await loadAllData();
  };

  const handleUpdateInitiativeStatus = async (id, status) => {
    await updateInitiativeStatus(id, status);
    await loadAllData();
  };

  const handleDeleteInitiative = async (id) => {
    await deleteInitiative(id);
    await loadAllData();
  };

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <div style={styles.brand}>
          <div style={styles.logoCircle}>
            <Leaf size={22} color="#ffffff" />
          </div>
          <div>
            <h1 style={styles.h1}>Campus Carbon Footprint Reduction</h1>
            <p style={styles.subtitle}>
              Monitor zone emissions across electricity, transport, water & waste
            </p>
          </div>
        </div>
        <button onClick={loadAllData} style={styles.refreshBtn}>
          <RefreshCw size={15} /> Refresh Data
        </button>
      </header>

      {error && <div style={styles.errorBanner}>{error}</div>}

      {loading ? (
        <div style={styles.loadingBox}>Loading campus sustainability data...</div>
      ) : (
        <main style={styles.container}>
          <SummaryCards summary={summary} />

          <EmissionCharts summary={summary} />

          <div style={styles.twoCol}>
            <ActivityForm
              zones={zones}
              onAddActivity={handleAddActivity}
              onAddZone={handleAddZone}
            />
            <RecommendationsPanel
              recommendations={recommendations}
              initiatives={initiatives}
              zones={zones}
              onAddInitiative={handleAddInitiative}
              onUpdateStatus={handleUpdateInitiativeStatus}
              onDeleteInitiative={handleDeleteInitiative}
            />
          </div>

          <section style={styles.tableCard}>
            <h3 style={styles.tableTitle}>Recent Activity Logs</h3>
            {activities.length === 0 ? (
              <p style={styles.emptyText}>No activity logs recorded yet.</p>
            ) : (
              <div style={{ overflowX: "auto" }}>
                <table style={styles.table}>
                  <thead>
                    <tr>
                      <th style={styles.th}>Zone</th>
                      <th style={styles.th}>Category</th>
                      <th style={styles.th}>Usage</th>
                      <th style={styles.th}>Month</th>
                      <th style={styles.th}>CO2e (kg)</th>
                      <th style={styles.th}>Notes</th>
                      <th style={styles.th}>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {activities.map((log) => (
                      <tr key={log.id}>
                        <td style={styles.td}>{log.zone_name}</td>
                        <td style={styles.td}>{log.category}</td>
                        <td style={styles.td}>
                          {log.quantity} {log.unit}
                        </td>
                        <td style={styles.td}>{log.month_year}</td>
                        <td style={{ ...styles.td, fontWeight: "700", color: "#059669" }}>
                          {log.co2e_kg}
                        </td>
                        <td style={styles.td}>{log.notes || "-"}</td>
                        <td style={styles.td}>
                          <button
                            onClick={() => handleDeleteActivity(log.id)}
                            title="Delete log"
                            style={styles.deleteBtn}
                          >
                            <Trash2 size={15} />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </main>
      )}
    </div>
  );
}

const styles = {
  page: {
    minHeight: "100vh",
    backgroundColor: "#f3f4f6",
    color: "#111827",
    fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
  },
  header: {
    backgroundColor: "#ffffff",
    borderBottom: "1px solid #e5e7eb",
    padding: "16px 28px",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: "12px",
  },
  brand: {
    display: "flex",
    alignItems: "center",
    gap: "12px",
  },
  logoCircle: {
    width: "40px",
    height: "40px",
    borderRadius: "10px",
    backgroundColor: "#059669",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
  },
  h1: {
    margin: 0,
    fontSize: "1.25rem",
    fontWeight: "700",
  },
  subtitle: {
    margin: "2px 0 0 0",
    fontSize: "0.85rem",
    color: "#6b7280",
  },
  refreshBtn: {
    display: "inline-flex",
    alignItems: "center",
    gap: "6px",
    padding: "8px 14px",
    backgroundColor: "#ffffff",
    border: "1px solid #d1d5db",
    borderRadius: "8px",
    fontWeight: "600",
    fontSize: "0.85rem",
    cursor: "pointer",
  },
  container: {
    maxWidth: "1240px",
    margin: "0 auto",
    padding: "24px",
  },
  twoCol: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(340px, 1fr))",
    gap: "18px",
    marginBottom: "24px",
  },
  tableCard: {
    backgroundColor: "#ffffff",
    border: "1px solid #e5e7eb",
    borderRadius: "12px",
    padding: "18px",
    boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
  },
  tableTitle: {
    margin: "0 0 14px 0",
    fontSize: "1rem",
    fontWeight: "600",
  },
  table: {
    width: "100%",
    borderCollapse: "collapse",
    fontSize: "0.88rem",
  },
  th: {
    textAlign: "left",
    padding: "10px",
    borderBottom: "2px solid #e5e7eb",
    color: "#4b5563",
    fontWeight: "600",
  },
  td: {
    padding: "10px",
    borderBottom: "1px solid #f3f4f6",
  },
  deleteBtn: {
    background: "transparent",
    border: "none",
    color: "#dc2626",
    cursor: "pointer",
  },
  errorBanner: {
    maxWidth: "1240px",
    margin: "16px auto 0",
    padding: "12px 16px",
    backgroundColor: "#fef2f2",
    color: "#991b1b",
    border: "1px solid #fecaca",
    borderRadius: "8px",
    fontSize: "0.9rem",
  },
  loadingBox: {
    textAlign: "center",
    padding: "60px 20px",
    color: "#4b5563",
  },
  emptyText: {
    color: "#6b7280",
    fontSize: "0.9rem",
  },
};