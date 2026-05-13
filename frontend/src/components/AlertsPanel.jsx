import { useEffect, useState } from "react";
import { api } from "../utils/api";

const tierBadge = {
  CRITICAL: "bg-red-500/20 text-red-400 border-red-500/30",
  HIGH: "bg-orange-500/20 text-orange-400 border-orange-500/30",
  MEDIUM: "bg-yellow-500/20 text-yellow-400 border-yellow-500/30",
  LOW: "bg-teal-500/20 text-teal-400 border-teal-500/30",
};

const driverIcons = {
  grid: (
    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
    </svg>
  ),
  battery: (
    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
        d="M4 6h16a1 1 0 011 1v10a1 1 0 01-1 1H4a1 1 0 01-1-1V7a1 1 0 011-1zm18 4v4" />
    </svg>
  ),
  dg: (
    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
        d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
    </svg>
  ),
};

export default function AlertsPanel({ onSiteSelect }) {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.alerts().then((d) => {
      setAlerts(d.alerts);
      setLoading(false);
    });
  }, []);

  if (loading) {
    return (
      <div className="glass-card p-4 h-full">
        <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-3">
          Alert Feed
        </h2>
        <div className="space-y-3">
          {[...Array(8)].map((_, i) => (
            <div key={i} className="h-20 bg-navy-700 rounded-lg animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="glass-card p-4 flex flex-col h-full">
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">
          Alert Feed
        </h2>
        <span className="text-[10px] text-slate-500">{alerts.length} sites</span>
      </div>

      <div className="flex-1 overflow-y-auto space-y-2 pr-1" style={{ maxHeight: "calc(100vh - 200px)" }}>
        {alerts.map((alert, i) => (
          <div
            key={alert.site_id}
            className={`p-3 rounded-lg border cursor-pointer transition-all hover:border-slate-500
              ${alert.risk_tier === "CRITICAL" ? "border-red-500/30 bg-red-500/5" : "border-slate-700/50 bg-navy-800/50"}
              ${i < 3 && alert.risk_tier === "CRITICAL" ? "pulse-dot" : ""}`}
            onClick={() => onSiteSelect?.(alert.site_id)}
          >
            <div className="flex items-center justify-between mb-1.5">
              <span className="font-mono text-xs text-slate-300">{alert.site_id}</span>
              <span className={`text-[10px] px-2 py-0.5 rounded-full border font-mono font-bold ${tierBadge[alert.risk_tier]}`}>
                {alert.risk_score?.toFixed(3)}
              </span>
            </div>

            <div className="flex items-center gap-2 text-[10px] text-slate-400 mb-1.5">
              <span>{alert.circle}</span>
              <span className="text-slate-600">|</span>
              <span>{alert.zone}</span>
              <span className="text-slate-600">|</span>
              <span className="flex items-center gap-1">
                {driverIcons[alert.primary_risk_driver]}
                {alert.primary_risk_driver?.toUpperCase()}
              </span>
            </div>

            <p className="text-[10px] text-amber-400/80 leading-tight">
              {alert.recommended_action}
            </p>

            {alert.estimated_time_to_failure_hrs != null && (
              <p className="text-[10px] text-red-400/70 mt-1 font-mono">
                TTF: {alert.estimated_time_to_failure_hrs.toFixed(1)}h
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
