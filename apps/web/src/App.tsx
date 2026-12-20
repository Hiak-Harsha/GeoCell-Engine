import { useState } from "react";
import { Link, Route, Routes, useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, getToken, PositionEstimateOut, setToken } from "./api/client";
import { MapExplorer } from "./components/MapExplorer";

function NavSidebar() {
  const { pathname } = useLocation();
  const links = [
    { to: "/", label: "01. Overview" },
    { to: "/explorer", label: "02. Geospatial Explorer" },
    { to: "/devices", label: "03. Devices & Consent" },
    { to: "/signals", label: "04. Data Quality & Signals" },
    { to: "/lab", label: "05. Positioning Lab" },
    { to: "/governance", label: "06. Governance & Integrations" },
  ];
  return (
    <aside style={{ width: 240, padding: 16, borderRight: "1px solid #1e293b", minHeight: "100vh" }}>
      <h2 style={{ margin: "0 0 4px 0", fontSize: 18, color: "#38bdf8" }}>MNGRE</h2>
      <p style={{ margin: "0 0 20px 0", fontSize: 12, color: "#94a3b8" }}>
        Geolocation Research Engine
      </p>
      <nav style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {links.map((l) => (
          <Link
            key={l.to}
            to={l.to}
            style={{
              padding: "8px 10px",
              borderRadius: 6,
              textDecoration: "none",
              fontSize: 14,
              color: pathname === l.to ? "#f8fafc" : "#94a3b8",
              background: pathname === l.to ? "#0f172a" : "transparent",
              border: pathname === l.to ? "1px solid #1e293b" : "1px solid transparent",
            }}
          >
            {l.label}
          </Link>
        ))}
      </nav>
    </aside>
  );
}

function OverviewPage() {
  const health = useQuery({ queryKey: ["health"], queryFn: api.health });
  const dq = useQuery({ queryKey: ["dq"], queryFn: api.dataQuality, enabled: Boolean(getToken()) });
  const op = useQuery({ queryKey: ["op"], queryFn: api.operatorStatus, enabled: Boolean(getToken()) });

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <h1 style={{ margin: 0, fontSize: 22 }}>Overview Dashboard</h1>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
        <div className="card">
          <div style={{ color: "#94a3b8", fontSize: 12 }}>API Health</div>
          <div style={{ fontSize: 20, fontWeight: 700, marginTop: 6 }}>
            {health.isLoading ? "Checking..." : health.data?.status ?? "Offline"}
          </div>
        </div>
        <div className="card">
          <div style={{ color: "#94a3b8", fontSize: 12 }}>Ingested Measurements</div>
          <div style={{ fontSize: 20, fontWeight: 700, marginTop: 6 }}>
            {getToken() ? (dq.data?.total_records ?? 0) : "Sign in required"}
          </div>
        </div>
        <div className="card">
          <div style={{ color: "#94a3b8", fontSize: 12 }}>Enrolled Devices (Measurements)</div>
          <div style={{ fontSize: 20, fontWeight: 700, marginTop: 6 }}>
            {getToken() ? (dq.data?.unique_devices ?? 0) : "Sign in required"}
          </div>
        </div>
        <div className="card">
          <div style={{ color: "#94a3b8", fontSize: 12 }}>Operator Integration</div>
          <div style={{ fontSize: 13, fontWeight: 600, marginTop: 6, color: "#fbbf24" }}>
            {getToken() ? (op.data?.status ?? "Checking...") : "Sign in required"}
          </div>
        </div>
      </div>
    </div>
  );
}

function DevicesPage() {
  const [email, setEmail] = useState("researcher@example.org");
  const [password, setPassword] = useState("strongpassword1");
  const [rawId, setRawId] = useState("+919876543210");
  const [model, setModel] = useState("Pixel 8");
  const [authMsg, setAuthMsg] = useState("");
  const devices = useQuery({ queryKey: ["devices"], queryFn: api.listDevices, enabled: Boolean(getToken()) });

  const handleLogin = async () => {
    try {
      await api.login(email, password);
      setAuthMsg("Authenticated.");
      devices.refetch();
    } catch (e) {
      setAuthMsg(String(e));
    }
  };

  const handleEnroll = async () => {
    try {
      const res = await api.enrollDevice(rawId, model, "Android 15");
      setAuthMsg(`Enrolled pseudonymous ref: ${res.device_ref}`);
      devices.refetch();
    } catch (e) {
      setAuthMsg(String(e));
    }
  };

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <h1 style={{ margin: 0, fontSize: 22 }}>Devices, Identity & Consent</h1>
      <div className="card" style={{ display: "grid", gap: 10, maxWidth: 480 }}>
        <strong>Researcher Authentication</strong>
        <input className="input" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" />
        <input
          className="input"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Password"
        />
        <div style={{ display: "flex", gap: 8 }}>
          <button className="btn" onClick={handleLogin}>Sign In</button>
          <button className="btn" onClick={() => { setToken(null); setAuthMsg("Signed out."); }}>Sign Out</button>
        </div>
        {authMsg && <div style={{ fontSize: 13, color: "#38bdf8" }}>{authMsg}</div>}
      </div>

      <div className="card" style={{ display: "grid", gap: 10, maxWidth: 480 }}>
        <strong>Enrol Test Device (Pseudonymised)</strong>
        <input className="input" value={rawId} onChange={(e) => setRawId(e.target.value)} placeholder="Device identifier" />
        <input className="input" value={model} onChange={(e) => setModel(e.target.value)} placeholder="Device model" />
        <button className="btn" onClick={handleEnroll}>Enrol Device</button>
      </div>

      <div className="card">
        <strong>Enrolled Devices ({devices.data?.length ?? 0})</strong>
        <ul style={{ fontSize: 14, color: "#cbd5e1" }}>
          {(devices.data ?? []).map((d) => (
            <li key={d.device_ref}>
              {d.device_ref} — {d.device_model} ({d.os_version}) [{d.status}]
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function DataQualityPage() {
  const dq = useQuery({ queryKey: ["dq"], queryFn: api.dataQuality, enabled: Boolean(getToken()) });
  const chartData = Object.entries(dq.data?.missingness_pct ?? {}).map(([field, pct]) => ({
    field,
    missingPct: pct,
  }));

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <h1 style={{ margin: 0, fontSize: 22 }}>Data Quality & Signal Missingness</h1>
      <div className="card" style={{ height: 320 }}>
        {chartData.length === 0 ? (
          <p style={{ color: "#94a3b8" }}>No measurement records available yet.</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <XAxis dataKey="field" stroke="#94a3b8" />
              <YAxis stroke="#94a3b8" />
              <Tooltip />
              <Bar dataKey="missingPct" fill="#38bdf8" />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}

function PositioningLabPage({
  onEstimate,
}: {
  onEstimate: (est: PositionEstimateOut) => void;
}) {
  const [deviceRef, setDeviceRef] = useState("");
  const [authRef, setAuthRef] = useState("");
  const [method, setMethod] = useState<"cell_id" | "weighted_centroid" | "multilateration_nls">(
    "multilateration_nls"
  );
  const [result, setResult] = useState<PositionEstimateOut | null>(null);
  const [error, setError] = useState("");

  const runEstimate = async () => {
    setError("");
    try {
      const res = await api.estimatePosition(deviceRef, authRef, method);
      setResult(res);
      onEstimate(res);
    } catch (e) {
      setError(String(e));
    }
  };

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <h1 style={{ margin: 0, fontSize: 22 }}>Positioning Laboratory</h1>
      <div className="card" style={{ display: "grid", gap: 10, maxWidth: 520 }}>
        <input className="input" value={deviceRef} onChange={(e) => setDeviceRef(e.target.value)} placeholder="Pseudonymous device_ref" />
        <input className="input" value={authRef} onChange={(e) => setAuthRef(e.target.value)} placeholder="Active authorisation_ref" />
        <select
          className="input"
          value={method}
          onChange={(e) => setMethod(e.target.value as typeof method)}
        >
          <option value="cell_id">Cell ID Baseline</option>
          <option value="weighted_centroid">Weighted Centroid (UTM)</option>
          <option value="multilateration_nls">Multilateration (NLS)</option>
        </select>
        <button className="btn" onClick={runEstimate}>Run Positioning Estimate</button>
        {error && <div style={{ color: "#f87171", fontSize: 13 }}>{error}</div>}
        {result && (
          <pre style={{ fontSize: 12, background: "#020617", padding: 10, borderRadius: 6, overflowX: "auto" }}>
            {JSON.stringify(result, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
}

function GovernancePage() {
  const op = useQuery({ queryKey: ["op"], queryFn: api.operatorStatus, enabled: Boolean(getToken()) });
  return (
    <div style={{ display: "grid", gap: 16 }}>
      <h1 style={{ margin: 0, fontSize: 22 }}>Governance & External Integrations</h1>
      <div className="card">
        <strong>Telecom Operator Adapter Status</strong>
        <pre style={{ fontSize: 12, color: "#fbbf24", marginTop: 8 }}>
          {JSON.stringify(op.data ?? { status: "Sign in to inspect integration status" }, null, 2)}
        </pre>
      </div>
    </div>
  );
}

export default function App() {
  const [lastEstimate, setLastEstimate] = useState<PositionEstimateOut | null>(null);

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <NavSidebar />
      <main style={{ flex: 1, padding: 24 }}>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route
            path="/explorer"
            element={
              <div style={{ display: "grid", gap: 16 }}>
                <h1 style={{ margin: 0, fontSize: 22 }}>Geospatial Explorer</h1>
                <MapExplorer
                  latitude={lastEstimate?.latitude ?? null}
                  longitude={lastEstimate?.longitude ?? null}
                  label={lastEstimate ? `${lastEstimate.method} (${lastEstimate.calibration_status})` : undefined}
                />
              </div>
            }
          />
          <Route path="/devices" element={<DevicesPage />} />
          <Route path="/signals" element={<DataQualityPage />} />
          <Route path="/lab" element={<PositioningLabPage onEstimate={setLastEstimate} />} />
          <Route path="/governance" element={<GovernancePage />} />
        </Routes>
      </main>
    </div>
  );
}
