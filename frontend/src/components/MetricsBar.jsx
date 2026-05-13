import { useEffect, useState } from "react";
import { api } from "../utils/api";

const tierColors = {
  critical: "text-red-400",
  high: "text-orange-400",
  medium: "text-yellow-400",
  low: "text-teal-400",
};

function KpiCard({ label, value, color, pulse }) {
  return (
    <div className="glass-card px-5 py-4 flex flex-col gap-1 min-w-[150px]">
      <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">
        {label}
      </span>
      <div className="flex items-center gap-2">
        {pulse && (
          <span className="pulse-dot inline-block w-2 h-2 rounded-full bg-red-500" />
        )}
        <span className={`font-mono text-2xl font-bold ${color || "text-white"}`}>
          {value ?? "—"}
        </span>
      </div>
    </div>
  );
}

export default function MetricsBar() {
  const [data, setData] = useState(null);

  useEffect(() => {
    api.summary().then(setData);
  }, []);

  if (!data) {
    return (
      <div className="flex gap-4 px-6 py-4 overflow-x-auto">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="glass-card px-5 py-4 min-w-[150px] h-20 animate-pulse bg-navy-700" />
        ))}
      </div>
    );
  }

  return (
    <header className="border-b border-slate-700/50 bg-navy-900/80 backdrop-blur-md sticky top-0 z-30">
      <div className="flex items-center justify-between px-6 py-3">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center">
            <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <div>
            <h1 className="text-lg font-bold text-white leading-tight">Indus Towers</h1>
            <p className="text-[10px] text-slate-400 uppercase tracking-[0.2em]">
              Risk Intelligence Platform
            </p>
          </div>
        </div>

        <div className="flex gap-3 overflow-x-auto">
          <KpiCard label="Total Sites" value={data.total_sites?.toLocaleString()} />
          <KpiCard label="Critical" value={data.critical} color={tierColors.critical} pulse />
          <KpiCard label="High Risk" value={data.high} color={tierColors.high} />
          <KpiCard label="Medium" value={data.medium} color={tierColors.medium} />
          <KpiCard label="Avg Risk" value={data.avg_risk_score?.toFixed(2)} color="text-white" />
          <KpiCard label="DG Fuel Critical" value={data.dg_fuel_critical} color="text-red-400" />
        </div>
      </div>
    </header>
  );
}
