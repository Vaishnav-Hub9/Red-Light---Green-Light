import type { SimulationRecord } from "@/types";

interface Props {
  history: SimulationRecord[];
  onReplay: (record: SimulationRecord) => void;
  onClear: () => void;
}

const CAUSE_ICON: Record<string, string> = {
  unplanned: "⚡",
  planned: "📅",
  breakdown: "🔧",
  accident: "⚠️",
};

const SCALE_COLOR: Record<string, string> = {
  small: "#4ade80",
  medium: "#fbbf24",
  large: "#f87171",
};

export default function SimulationHistory({ history, onReplay, onClear }: Props) {
  if (history.length === 0) return null;

  return (
    <div
      className="absolute bottom-16 left-4 z-50 slide-in-up"
      style={{ width: "295px" }}
    >
      <div className="glass rounded-2xl overflow-hidden">
        {/* Header */}
        <div
          className="flex items-center justify-between px-4 py-3"
          style={{ borderBottom: "1px solid rgba(100,140,200,0.1)" }}
        >
          <div className="flex items-center gap-2">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#a78bfa" strokeWidth="2">
              <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
            </svg>
            <span
              className="text-[11px] font-bold uppercase tracking-[0.15em]"
              style={{ color: "rgba(160,200,255,0.6)" }}
            >
              Simulation History
            </span>
            <span
              className="text-[10px] font-bold px-1.5 py-0.5 rounded-full"
              style={{ background: "rgba(167,139,250,0.15)", color: "#a78bfa", border: "1px solid rgba(167,139,250,0.25)" }}
            >
              {history.length}
            </span>
          </div>
          <button
            onClick={onClear}
            className="text-[10px] font-semibold transition-colors"
            style={{ color: "rgba(140,170,215,0.4)" }}
            onMouseEnter={e => (e.currentTarget.style.color = "#f87171")}
            onMouseLeave={e => (e.currentTarget.style.color = "rgba(140,170,215,0.4)")}
          >
            Clear all
          </button>
        </div>

        {/* List */}
        <div className="max-h-52 overflow-y-auto">
          {history.map((rec, i) => (
            <HistoryItem key={rec.id} record={rec} index={i} onReplay={onReplay} isLatest={i === 0} />
          ))}
        </div>
      </div>
    </div>
  );
}

function HistoryItem({
  record,
  index,
  onReplay,
  isLatest,
}: {
  record: SimulationRecord;
  index: number;
  onReplay: (r: SimulationRecord) => void;
  isLatest: boolean;
}) {
  const timeStr = record.timestamp.toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
  const scaleColor = SCALE_COLOR[record.form.scale] ?? "#38bdf8";
  const impactMultiplier = (1 + record.maxImpact * 5.2).toFixed(1);

  return (
    <div
      className="history-item flex items-center gap-3 px-4 py-3 cursor-pointer transition-all group"
      style={{
        borderBottom: "1px solid rgba(100,140,200,0.07)",
        animationDelay: `${index * 60}ms`,
        background: isLatest ? "rgba(56,189,248,0.04)" : "transparent",
      }}
      onClick={() => onReplay(record)}
      onMouseEnter={e => (e.currentTarget.style.background = "rgba(56,189,248,0.07)")}
      onMouseLeave={e => (e.currentTarget.style.background = isLatest ? "rgba(56,189,248,0.04)" : "transparent")}
    >
      {/* Icon */}
      <div
        className="w-8 h-8 rounded-xl flex items-center justify-center text-sm flex-shrink-0"
        style={{
          background: `${scaleColor}18`,
          border: `1px solid ${scaleColor}30`,
        }}
      >
        {CAUSE_ICON[record.form.cause] ?? "📍"}
      </div>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-1.5 mb-0.5">
          <span className="text-[12px] font-semibold text-white capitalize truncate">
            {record.form.event_cause}
          </span>
          {isLatest && (
            <span
              className="text-[9px] font-bold px-1.5 py-0.5 rounded-full flex-shrink-0"
              style={{ background: "rgba(56,189,248,0.15)", color: "#38bdf8", border: "1px solid rgba(56,189,248,0.25)" }}
            >
              LATEST
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono" style={{ color: "rgba(140,175,220,0.5)" }}>
            {timeStr}
          </span>
          <span
            className="text-[10px] font-semibold"
            style={{ color: scaleColor }}
          >
            {record.form.scale}
          </span>
          <span className="text-[10px] font-mono" style={{ color: "rgba(160,190,235,0.45)" }}>
            {record.form.event_lat.toFixed(3)}°N
          </span>
        </div>
      </div>

      {/* Impact + Replay */}
      <div className="flex flex-col items-end gap-1 flex-shrink-0">
        <span className="text-[14px] font-black text-white">{impactMultiplier}×</span>
        <div
          className="flex items-center gap-1 text-[10px] font-semibold opacity-0 group-hover:opacity-100 transition-opacity"
          style={{ color: "#38bdf8" }}
        >
          <svg width="9" height="9" viewBox="0 0 24 24" fill="currentColor">
            <polygon points="5 3 19 12 5 21 5 3" />
          </svg>
          Replay
        </div>
      </div>
    </div>
  );
}
