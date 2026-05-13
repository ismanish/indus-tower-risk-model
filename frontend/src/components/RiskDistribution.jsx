import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import { api } from "../utils/api";

const TIER_COLORS = {
  CRITICAL: "#EF4444",
  HIGH: "#F97316",
  MEDIUM: "#EAB308",
  LOW: "#06B6D4",
};
const TIERS = ["CRITICAL", "HIGH", "MEDIUM", "LOW"];

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload) return null;
  return (
    <div className="bg-navy-800 border border-slate-600 rounded-lg px-3 py-2 text-xs">
      <p className="text-slate-300 font-semibold mb-1">{label}</p>
      {payload.map((p) => (
        <p key={p.name} style={{ color: p.fill || p.color }}>
          {p.name}: {p.value}
        </p>
      ))}
    </div>
  );
};

export default function RiskDistribution() {
  const [data, setData] = useState(null);

  useEffect(() => {
    api.riskDistribution().then(setData);
  }, []);

  if (!data) {
    return (
      <div className="glass-card p-4 h-64 animate-pulse" />
    );
  }

  const circleData = data.by_circle
    .map((c) => ({
      name: c.circle,
      ...Object.fromEntries(TIERS.map((t) => [t, c[t] || 0])),
      total: TIERS.reduce((sum, t) => sum + (c[t] || 0), 0),
    }))
    .sort((a, b) => (b.CRITICAL + b.HIGH) - (a.CRITICAL + a.HIGH))
    .slice(0, 12);

  const overallPie = TIERS.map((t) => ({
    name: t,
    value: data.overall[t] || 0,
  }));

  const zoneData = data.by_zone.map((z) => ({
    name: z.zone,
    ...Object.fromEntries(TIERS.map((t) => [t, z[t] || 0])),
  }));

  return (
    <div className="glass-card p-4">
      <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4">
        Risk Distribution
      </h2>

      <div className="grid grid-cols-2 gap-4">
        {/* Circle bar chart */}
        <div>
          <p className="text-[10px] text-slate-500 uppercase mb-2">By Telecom Circle (Top 12)</p>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={circleData} layout="vertical" margin={{ left: 60, right: 10, top: 0, bottom: 0 }}>
              <XAxis type="number" tick={{ fontSize: 10, fill: "#94A3B8" }} />
              <YAxis
                type="category"
                dataKey="name"
                tick={{ fontSize: 9, fill: "#94A3B8" }}
                width={55}
              />
              <Tooltip content={<CustomTooltip />} />
              {TIERS.map((t) => (
                <Bar key={t} dataKey={t} stackId="a" fill={TIER_COLORS[t]} radius={0} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Overall donut */}
        <div>
          <p className="text-[10px] text-slate-500 uppercase mb-2">Overall Tier Distribution</p>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie
                data={overallPie}
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={80}
                paddingAngle={3}
                dataKey="value"
                label={({ name, value }) => `${name}: ${value}`}
              >
                {overallPie.map((entry) => (
                  <Cell key={entry.name} fill={TIER_COLORS[entry.name]} />
                ))}
              </Pie>
              <Tooltip content={<CustomTooltip />} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Zone bar chart */}
        <div className="col-span-2">
          <p className="text-[10px] text-slate-500 uppercase mb-2">By Zone Type</p>
          <ResponsiveContainer width="100%" height={150}>
            <BarChart data={zoneData} margin={{ left: 10, right: 10, top: 0, bottom: 0 }}>
              <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#94A3B8" }} />
              <YAxis tick={{ fontSize: 10, fill: "#94A3B8" }} />
              <Tooltip content={<CustomTooltip />} />
              {TIERS.map((t) => (
                <Bar key={t} dataKey={t} stackId="a" fill={TIER_COLORS[t]} radius={0} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
