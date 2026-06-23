import { useMemo } from "react";
import type { PredictResponse } from "@/types";

interface Props { data: PredictResponse }

function haversine(lat1: number, lon1: number, lat2: number, lon2: number) {
  const R = 6371;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos((lat1 * Math.PI) / 180) * Math.cos((lat2 * Math.PI) / 180) * Math.sin(dLon / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

export default function AnalyticsOverlay({ data }: Props) {
  const stats = useMemo(() => {
    const weights = data.heatmap_data.map(p => p.weight);
    const maxW = Math.max(...weights);
    const avgW = weights.reduce((a, b) => a + b, 0) / weights.length;
    const critical = weights.filter(w => w > 0.65).length;
    const [eLon, eLat] = data.event_epicenter;
    let maxRadius = 0;
    data.heatmap_data.forEach(({ position }) => {
      const d = haversine(eLat, eLon, position[1], position[0]);
      if (d > maxRadius) maxRadius = d;
    });
    const severityLabel = maxW > 0.8 ? "CRITICAL" : maxW > 0.55 ? "SEVERE" : maxW > 0.3 ? "MODERATE" : "LOW";
    const severityColor = maxW > 0.8 ? "#f87171" : maxW > 0.55 ? "#fb923c" : maxW > 0.3 ? "#fbbf24" : "#4ade80";
    const impact = (1 + maxW * 5.2).toFixed(1);
    const clearMins = Math.round(20 + maxW * 95 + critical * 8);

    // Bucket distribution (5 buckets)
    const buckets = [0, 0, 0, 0, 0];
    weights.forEach(w => { const i = Math.min(4, Math.floor(w * 5)); buckets[i]++; });
    const bucketMax = Math.max(...buckets, 1);

    return { maxW, avgW, critical, maxRadius, affectedZones: data.heatmap_data.length, severityLabel, severityColor, impact, clearMins, buckets, bucketMax };
  }, [data]);

  const barColor = stats.maxW > 0.7
    ? "linear-gradient(90deg,#ef4444,#dc2626)"
    : stats.maxW > 0.4
    ? "linear-gradient(90deg,#f59e0b,#ef4444)"
    : "linear-gradient(90deg,#22c55e,#84cc16)";

  return (
    <div className="absolute top-20 right-4 z-50 slide-in-right" style={{ width: 272 }}>

      {/* Hero card */}
      <div className="glass rounded-2xl p-4 mb-2.5 relative">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75" style={{ background: stats.severityColor }}/>
              <span className="relative inline-flex rounded-full h-2 w-2" style={{ background: stats.severityColor }}/>
            </span>
            <span className="text-[10px] font-bold uppercase tracking-[0.15em]" style={{ color: "rgba(160,200,255,0.6)" }}>Impact Report</span>
          </div>
          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full"
            style={{ color: stats.severityColor, background: `${stats.severityColor}18`, border: `1px solid ${stats.severityColor}40` }}>
            {stats.severityLabel}
          </span>
        </div>

        <div className="flex items-baseline gap-2 mb-0.5">
          <span className="text-[44px] font-black tracking-tight text-white" style={{ lineHeight: 1 }}>{stats.impact}</span>
          <div>
            <span className="text-lg font-bold" style={{ color: "rgba(200,220,255,0.5)" }}>×</span>
            <p className="text-[11px]" style={{ color: "rgba(160,195,240,0.5)" }}>peak impact</p>
          </div>
        </div>
        <p className="text-[11px] mb-3" style={{ color: "rgba(140,170,210,0.5)" }}>Maximum traffic impact multiplier</p>

        {/* Congestion bar */}
        <div className="mb-1">
          <div className="flex justify-between mb-1">
            <span className="text-[10px] font-semibold uppercase tracking-wider" style={{ color: "rgba(140,175,220,0.5)" }}>Peak Congestion</span>
            <span className="text-[11px] font-bold text-white">{(stats.maxW * 100).toFixed(0)}%</span>
          </div>
          <div className="h-1.5 rounded-full overflow-hidden" style={{ background: "rgba(255,255,255,0.06)" }}>
            <div className="h-full rounded-full transition-all duration-1000" style={{ width: `${stats.maxW * 100}%`, background: barColor, boxShadow: "0 0 8px rgba(239,68,68,0.4)" }}/>
          </div>
        </div>

        {/* Clearance time */}
        <div className="mt-2.5 flex items-center gap-2 px-2.5 py-2 rounded-lg" style={{ background: "rgba(56,189,248,0.07)", border: "1px solid rgba(56,189,248,0.12)" }}>
          <span className="text-sm">⏱️</span>
          <div>
            <p className="text-[10px]" style={{ color: "rgba(140,175,220,0.5)" }}>Estimated Clearance</p>
            <p className="text-[13px] font-bold" style={{ color: "#7dd3fc" }}>~{stats.clearMins} minutes</p>
          </div>
        </div>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 gap-2 mb-2.5">
        <StatTile icon="📍" label="Affected Radius" value={`${stats.maxRadius.toFixed(1)} km`} accent="#38bdf8"/>
        <StatTile icon="⚠️" label="Critical Zones"  value={String(stats.critical)}             accent="#f87171"/>
        <StatTile icon="🗺️" label="Heatmap Points"  value={String(stats.affectedZones)}        accent="#a78bfa"/>
        <StatTile icon="📊" label="Avg Congestion"  value={`${(stats.avgW * 100).toFixed(0)}%`} accent="#fbbf24"/>
      </div>

      {/* Distribution chart */}
      <div className="glass-card rounded-xl p-3 mb-2.5">
        <p className="text-[10px] font-bold uppercase tracking-[0.15em] mb-2" style={{ color: "rgba(100,160,255,0.5)" }}>Weight Distribution</p>
        <div className="flex items-end gap-1.5 h-12">
          {stats.buckets.map((count, i) => {
            const pct = count / stats.bucketMax;
            const colors = ["#22c55e", "#84cc16", "#eab308", "#f97316", "#ef4444"];
            const labels = ["0–20", "20–40", "40–60", "60–80", "80+"];
            return (
              <div key={i} className="flex-1 flex flex-col items-center gap-1">
                <div className="w-full rounded-t-sm transition-all duration-700" style={{ height: `${Math.max(4, pct * 40)}px`, background: colors[i], opacity: 0.85 }}/>
                <span className="text-[8px]" style={{ color: "rgba(140,175,220,0.4)" }}>{labels[i]}%</span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Epicenter */}
      <div className="glass-card rounded-xl px-3.5 py-2.5">
        <p className="text-[10px] font-bold uppercase tracking-[0.15em] mb-1.5" style={{ color: "rgba(100,160,255,0.5)" }}>Event Epicenter</p>
        <div className="flex items-center gap-2">
          <span className="text-[11px] font-mono" style={{ color: "#7dd3fc" }}>{data.event_epicenter[1].toFixed(4)}°N</span>
          <div className="w-px h-3" style={{ background: "rgba(100,140,200,0.2)" }}/>
          <span className="text-[11px] font-mono" style={{ color: "#7dd3fc" }}>{data.event_epicenter[0].toFixed(4)}°E</span>
        </div>
      </div>
    </div>
  );
}

function StatTile({ icon, label, value, accent }: { icon: string; label: string; value: string; accent: string }) {
  return (
    <div className="glass-card rounded-xl p-3">
      <div className="text-base mb-1">{icon}</div>
      <div className="text-[17px] font-bold text-white leading-none mb-1">{value}</div>
      <div className="text-[10px] leading-tight" style={{ color: "rgba(150,185,230,0.5)" }}>{label}</div>
    </div>
  );
}
