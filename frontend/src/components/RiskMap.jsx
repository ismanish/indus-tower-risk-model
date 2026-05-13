import { useEffect, useState, useMemo } from "react";
import { api } from "../utils/api";

const INDIA_BOUNDS = { minLat: 7, maxLat: 37, minLng: 68, maxLng: 98 };
const VIEW_W = 600;
const VIEW_H = 700;

const TIER_COLORS = {
  CRITICAL: "#EF4444",
  HIGH: "#F97316",
  MEDIUM: "#EAB308",
  LOW: "#06B6D4",
};

function toSVG(lat, lng) {
  const x = ((lng - INDIA_BOUNDS.minLng) / (INDIA_BOUNDS.maxLng - INDIA_BOUNDS.minLng)) * VIEW_W;
  const y = VIEW_H - ((lat - INDIA_BOUNDS.minLat) / (INDIA_BOUNDS.maxLat - INDIA_BOUNDS.minLat)) * VIEW_H;
  return { x, y };
}

// Simplified India outline path
const INDIA_OUTLINE = `M 305,35 C 295,40 280,38 270,42 L 255,55 L 245,58 L 230,70 L 215,85
  L 195,95 L 175,98 L 155,105 L 140,115 L 125,130 L 110,150 L 95,175
  L 85,200 L 80,225 L 78,250 L 82,275 L 90,300 L 100,325 L 115,350
  L 135,375 L 155,400 L 170,425 L 185,450 L 200,475 L 215,500 L 228,525
  L 240,550 L 250,575 L 255,595 L 250,615 L 242,630 L 250,645 L 265,655
  L 275,650 L 280,635 L 290,615 L 305,590 L 320,560 L 335,535 L 348,510
  L 360,485 L 370,460 L 378,435 L 385,410 L 395,385 L 410,360 L 425,340
  L 440,318 L 455,298 L 465,275 L 470,250 L 468,225 L 460,205 L 450,188
  L 445,170 L 440,155 L 435,140 L 420,125 L 405,110 L 395,100 L 385,88
  L 375,75 L 365,62 L 350,50 L 335,42 L 320,38 Z`;

export default function RiskMap({ onSiteSelect }) {
  const [sites, setSites] = useState([]);
  const [hoveredSite, setHoveredSite] = useState(null);

  useEffect(() => {
    api.mapData().then((d) => setSites(d.sites));
  }, []);

  const points = useMemo(
    () =>
      sites.map((s) => ({
        ...s,
        ...toSVG(s.latitude, s.longitude),
      })),
    [sites]
  );

  const tierCounts = useMemo(() => {
    const counts = { CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0 };
    sites.forEach((s) => counts[s.risk_tier]++);
    return counts;
  }, [sites]);

  return (
    <div className="glass-card p-4">
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">
          Site Risk Map — India
        </h2>
        <div className="flex gap-3 text-[10px]">
          {Object.entries(TIER_COLORS).map(([tier, color]) => (
            <span key={tier} className="flex items-center gap-1">
              <span className="w-2 h-2 rounded-full" style={{ background: color }} />
              <span className="text-slate-400">
                {tier} ({tierCounts[tier]})
              </span>
            </span>
          ))}
        </div>
      </div>

      <svg viewBox={`0 0 ${VIEW_W} ${VIEW_H}`} className="w-full h-auto max-h-[520px]">
        <defs>
          <radialGradient id="glow-critical">
            <stop offset="0%" stopColor="#EF4444" stopOpacity="0.6" />
            <stop offset="100%" stopColor="#EF4444" stopOpacity="0" />
          </radialGradient>
          <filter id="site-glow">
            <feGaussianBlur stdDeviation="2" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {/* India outline */}
        <path
          d={INDIA_OUTLINE}
          fill="rgba(30,41,59,0.4)"
          stroke="rgba(100,116,139,0.3)"
          strokeWidth="1.5"
        />

        {/* Site dots */}
        {points.map((p) => (
          <circle
            key={p.site_id}
            cx={p.x}
            cy={p.y}
            r={p.risk_tier === "CRITICAL" ? 4.5 : p.risk_tier === "HIGH" ? 3.5 : 2.5}
            fill={TIER_COLORS[p.risk_tier]}
            opacity={p.risk_tier === "LOW" ? 0.5 : 0.85}
            className="cursor-pointer transition-all duration-150"
            filter={p.risk_tier === "CRITICAL" ? "url(#site-glow)" : undefined}
            onMouseEnter={() => setHoveredSite(p)}
            onMouseLeave={() => setHoveredSite(null)}
            onClick={() => onSiteSelect?.(p.site_id)}
          />
        ))}

        {/* Tooltip */}
        {hoveredSite && (
          <g>
            <rect
              x={Math.min(hoveredSite.x + 10, VIEW_W - 155)}
              y={hoveredSite.y - 40}
              width="150"
              height="35"
              rx="6"
              fill="#1E293B"
              stroke={TIER_COLORS[hoveredSite.risk_tier]}
              strokeWidth="1"
              opacity="0.95"
            />
            <text
              x={Math.min(hoveredSite.x + 18, VIEW_W - 147)}
              y={hoveredSite.y - 24}
              fill="white"
              fontSize="10"
              fontFamily="JetBrains Mono"
            >
              {hoveredSite.site_id}
            </text>
            <text
              x={Math.min(hoveredSite.x + 18, VIEW_W - 147)}
              y={hoveredSite.y - 12}
              fill={TIER_COLORS[hoveredSite.risk_tier]}
              fontSize="10"
              fontFamily="JetBrains Mono"
              fontWeight="bold"
            >
              Risk: {hoveredSite.risk_score?.toFixed(3)} ({hoveredSite.risk_tier})
            </text>
          </g>
        )}
      </svg>
    </div>
  );
}
