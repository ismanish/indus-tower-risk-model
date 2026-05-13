import { useEffect, useState } from "react";
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  AreaChart, Area,
} from "recharts";
import { api } from "../utils/api";

const TIER_COLORS = {
  CRITICAL: "#EF4444",
  HIGH: "#F97316",
  MEDIUM: "#EAB308",
  LOW: "#06B6D4",
};

function PowerBlock({ label, status, value, subtext }) {
  const statusColor = status === "good" ? "border-teal-500 bg-teal-500/10"
    : status === "warning" ? "border-yellow-500 bg-yellow-500/10"
    : "border-red-500 bg-red-500/10";
  const dotColor = status === "good" ? "bg-teal-400"
    : status === "warning" ? "bg-yellow-400" : "bg-red-400";

  return (
    <div className={`border rounded-lg p-3 ${statusColor}`}>
      <div className="flex items-center gap-2 mb-1">
        <span className={`w-2 h-2 rounded-full ${dotColor}`} />
        <span className="text-[10px] text-slate-400 uppercase font-semibold">{label}</span>
      </div>
      <p className="font-mono text-lg font-bold text-white">{value}</p>
      {subtext && <p className="text-[10px] text-slate-500">{subtext}</p>}
    </div>
  );
}

const SmallTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-navy-800 border border-slate-600 rounded px-2 py-1 text-[10px]">
      <p className="text-slate-400">{label}</p>
      {payload.map((p) => (
        <p key={p.name} style={{ color: p.stroke || p.color }}>
          {p.name}: {typeof p.value === "number" ? p.value.toFixed(1) : p.value}
        </p>
      ))}
    </div>
  );
};

export default function SiteDetail({ siteId, onClose }) {
  const [site, setSite] = useState(null);
  const [telemetry, setTelemetry] = useState([]);

  useEffect(() => {
    if (!siteId) return;
    api.site(siteId).then(setSite);
    api.telemetry(siteId).then((d) => {
      setTelemetry(
        d.telemetry?.map((t) => ({
          ...t,
          time: t.timestamp?.split(" ")[1]?.slice(0, 5) || "",
          grid_on: t.grid_status === "ON" ? 1 : 0,
          dg_on: t.dg_running ? 1 : 0,
        })) || []
      );
    });
  }, [siteId]);

  if (!siteId) return null;

  if (!site) {
    return (
      <div className="fixed inset-y-0 right-0 w-[480px] bg-navy-900 border-l border-slate-700 z-40 p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-8 bg-navy-700 rounded w-3/4" />
          <div className="h-4 bg-navy-700 rounded w-1/2" />
          <div className="h-40 bg-navy-700 rounded" />
        </div>
      </div>
    );
  }

  const gridStatus = site.grid_availability_ratio > 0.7 ? "good" : site.grid_availability_ratio > 0.4 ? "warning" : "critical";
  const batteryStatus = site.battery_soc_current > 50 ? "good" : site.battery_soc_current > 20 ? "warning" : "critical";
  const dgStatus = site.dg_fuel_level_pct_current > 30 ? "good" : site.dg_fuel_level_pct_current > 10 ? "warning" : "critical";

  const riskBreakdown = [
    { name: "Grid", value: Math.round((1 - (site.grid_availability_ratio || 0)) * 100), color: "#F59E0B" },
    { name: "Battery", value: Math.round((1 - (site.battery_soc_current || 0) / 100) * 100), color: "#06B6D4" },
    { name: "DG", value: Math.round((1 - (site.dg_fuel_level_pct_current || 0) / 100) * 100), color: "#8B5CF6" },
  ];

  return (
    <div className="fixed inset-y-0 right-0 w-[480px] bg-navy-900 border-l border-slate-700/80 z-40 overflow-y-auto shadow-2xl">
      {/* Header */}
      <div className="sticky top-0 bg-navy-900/95 backdrop-blur-sm border-b border-slate-700/50 p-4 flex items-center justify-between z-10">
        <div>
          <h3 className="font-mono text-sm font-bold text-white">{site.site_id}</h3>
          <p className="text-[10px] text-slate-400">
            {site.site_name} · {site.circle} · {site.zone}
          </p>
        </div>
        <button
          onClick={onClose}
          className="w-8 h-8 rounded-lg bg-slate-800 hover:bg-slate-700 flex items-center justify-center text-slate-400 hover:text-white transition-colors"
        >
          ✕
        </button>
      </div>

      <div className="p-4 space-y-4">
        {/* Risk gauge */}
        <div className="flex items-center gap-4">
          <div className="relative w-24 h-24">
            <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
              <circle cx="50" cy="50" r="42" fill="none" stroke="#1E293B" strokeWidth="8" />
              <circle
                cx="50" cy="50" r="42" fill="none"
                stroke={TIER_COLORS[site.risk_tier] || "#06B6D4"}
                strokeWidth="8"
                strokeDasharray={`${(site.risk_score || 0) * 264} 264`}
                strokeLinecap="round"
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="font-mono text-lg font-bold text-white">
                {(site.risk_score || 0).toFixed(2)}
              </span>
              <span
                className="text-[9px] font-bold uppercase"
                style={{ color: TIER_COLORS[site.risk_tier] }}
              >
                {site.risk_tier}
              </span>
            </div>
          </div>

          <div className="flex-1 space-y-2">
            <div className="text-[10px] text-slate-400">
              <span className="text-slate-500">Primary Driver:</span>{" "}
              <span className="text-white font-semibold uppercase">{site.primary_risk_driver}</span>
            </div>
            <div className="text-[10px] text-slate-400">
              <span className="text-slate-500">Time to Failure:</span>{" "}
              <span className="text-amber-400 font-mono font-bold">
                {site.estimated_time_to_failure_hrs?.toFixed(1)}h
              </span>
            </div>
            <div className="text-[10px] text-slate-400">
              <span className="text-slate-500">Tenants:</span>{" "}
              <span className="text-white">{site.num_tenants}</span>
            </div>
          </div>
        </div>

        {/* Power chain */}
        <div>
          <p className="text-[10px] text-slate-500 uppercase mb-2 font-semibold">Power Chain Status</p>
          <div className="grid grid-cols-3 gap-2">
            <PowerBlock
              label="Grid"
              status={gridStatus}
              value={`${((site.grid_availability_ratio || 0) * 100).toFixed(0)}%`}
              subtext="Availability"
            />
            <PowerBlock
              label="Battery"
              status={batteryStatus}
              value={`${(site.battery_soc_current || 0).toFixed(0)}%`}
              subtext={`Health: ${((site.battery_health_score || 0) * 100).toFixed(0)}%`}
            />
            <PowerBlock
              label="DG"
              status={dgStatus}
              value={`${(site.dg_fuel_level_pct_current || 0).toFixed(0)}%`}
              subtext={`RTH: ${(site.dg_estimated_runtime_hrs || 0).toFixed(1)}h`}
            />
          </div>

          {/* Arrow connectors */}
          <div className="flex items-center justify-center gap-1 my-1 text-slate-600 text-[10px]">
            <span className="flex-1 text-center">Grid → Battery → DG → Site Down</span>
          </div>
        </div>

        {/* Risk breakdown bars */}
        <div>
          <p className="text-[10px] text-slate-500 uppercase mb-2 font-semibold">Risk Contribution</p>
          <div className="space-y-2">
            {riskBreakdown.map((r) => (
              <div key={r.name} className="flex items-center gap-2">
                <span className="text-[10px] text-slate-400 w-14">{r.name}</span>
                <div className="flex-1 h-2.5 bg-slate-800 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{ width: `${r.value}%`, background: r.color }}
                  />
                </div>
                <span className="font-mono text-[10px] text-slate-400 w-8 text-right">{r.value}%</span>
              </div>
            ))}
          </div>
        </div>

        {/* Telemetry charts */}
        {telemetry.length > 0 && (
          <div className="space-y-3">
            <p className="text-[10px] text-slate-500 uppercase font-semibold">Telemetry (72h)</p>

            <div>
              <p className="text-[9px] text-slate-500 mb-1">Grid Status & Battery SoC</p>
              <ResponsiveContainer width="100%" height={120}>
                <AreaChart data={telemetry} margin={{ left: 0, right: 0, top: 5, bottom: 0 }}>
                  <XAxis dataKey="time" tick={{ fontSize: 8, fill: "#64748B" }} interval={11} />
                  <YAxis tick={{ fontSize: 8, fill: "#64748B" }} domain={[0, 100]} />
                  <Tooltip content={<SmallTooltip />} />
                  <Area type="stepAfter" dataKey="grid_on" name="Grid ON"
                    stroke="#F59E0B" fill="#F59E0B" fillOpacity={0.1} strokeWidth={1}
                    dot={false} yAxisId={0} />
                  <Area type="monotone" dataKey="battery_soc_pct" name="Battery SoC"
                    stroke="#06B6D4" fill="#06B6D4" fillOpacity={0.15} strokeWidth={1.5} dot={false} />
                </AreaChart>
              </ResponsiveContainer>
            </div>

            <div>
              <p className="text-[9px] text-slate-500 mb-1">DG Fuel Level</p>
              <ResponsiveContainer width="100%" height={90}>
                <LineChart data={telemetry} margin={{ left: 0, right: 0, top: 5, bottom: 0 }}>
                  <XAxis dataKey="time" tick={{ fontSize: 8, fill: "#64748B" }} interval={11} />
                  <YAxis tick={{ fontSize: 8, fill: "#64748B" }} domain={[0, 100]} />
                  <Tooltip content={<SmallTooltip />} />
                  <Line type="monotone" dataKey="dg_fuel_level_pct" name="DG Fuel %"
                    stroke="#8B5CF6" strokeWidth={1.5} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div>
              <p className="text-[9px] text-slate-500 mb-1">Battery Temperature</p>
              <ResponsiveContainer width="100%" height={90}>
                <LineChart data={telemetry} margin={{ left: 0, right: 0, top: 5, bottom: 0 }}>
                  <XAxis dataKey="time" tick={{ fontSize: 8, fill: "#64748B" }} interval={11} />
                  <YAxis tick={{ fontSize: 8, fill: "#64748B" }} />
                  <Tooltip content={<SmallTooltip />} />
                  <Line type="monotone" dataKey="battery_temp_c" name="Battery °C"
                    stroke="#EF4444" strokeWidth={1.5} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Recommended action */}
        <div className="border border-amber-500/30 rounded-lg p-3 bg-amber-500/5">
          <p className="text-[10px] text-amber-400 uppercase font-semibold mb-1">Recommended Action</p>
          <p className="text-xs text-slate-300">{site.recommended_action}</p>
        </div>
      </div>
    </div>
  );
}
