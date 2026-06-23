import { useMemo } from "react";
import type { PredictResponse } from "@/types";

interface Props {
  data: PredictResponse;
}

export default function TopInfoBar({ data }: Props) {
  const stats = useMemo(() => {
    const weights = data.heatmap_data.map(p => p.weight);
    const max = Math.max(...weights);
    const critical = weights.filter(w => w > 0.7).length;
    const clearMinutes = Math.round(20 + max * 95 + critical * 8);
    const confidence = Math.round(78 + max * 18);
    const severity = max > 0.8 ? "CRITICAL" : max > 0.55 ? "SEVERE" : max > 0.3 ? "MODERATE" : "LOW";
    const severityColor = max > 0.8 ? "#f87171" : max > 0.55 ? "#fb923c" : max > 0.3 ? "#fbbf24" : "#4ade80";
    return { max, critical, clearMinutes, confidence, severity, severityColor };
  }, [data]);

  const items = [
    { icon: "🚨", label: "Alert Level", value: stats.severity, valueStyle: { color: stats.severityColor, fontWeight: 800 } },
    { icon: "⚠️", label: "Critical Zones", value: `${stats.critical}` },
    { icon: "⏱️", label: "Est. Clearance", value: `~${stats.clearMinutes} min` },
    { icon: "📡", label: "Model Confidence", value: `${stats.confidence}%` },
    { icon: "🕐", label: "Simulated at", value: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }) },
  ];

  return (
    <div className="absolute top-4 left-1/2 z-50 slide-in-up"
      style={{ transform: "translateX(calc(-50% + 155px))" }}>
      <div className="glass rounded-2xl px-4 py-2.5 flex items-center gap-4">
        {items.map((item, i) => (
          <div key={i} className="flex items-center gap-2">
            {i > 0 && <div className="w-px h-4 rounded-full" style={{ background: "rgba(100,140,200,0.2)" }}/>}
            <span className="text-xs">{item.icon}</span>
            <div>
              <p className="text-[9px] uppercase tracking-wider" style={{ color: "rgba(140,175,220,0.5)" }}>{item.label}</p>
              <p className="text-[12px] font-bold text-white leading-tight" style={item.valueStyle}>{item.value}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
