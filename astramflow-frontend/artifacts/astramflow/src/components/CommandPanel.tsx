import { type Dispatch, type SetStateAction } from "react";
import type { SimulationForm } from "@/types";

interface Props {
  form: SimulationForm;
  setForm: Dispatch<SetStateAction<SimulationForm>>;
  loading: boolean;
  error: string | null;
  onSimulate: () => void;
  hasResult: boolean;
  layers: { heatmap: boolean; hotspots: boolean; corridors: boolean };
  onToggleLayer: (k: "heatmap" | "hotspots" | "corridors") => void;
}

const CAUSE_OPTIONS = [
  { value: "unplanned", label: "Unplanned Event", icon: "⚡" },
  { value: "planned",   label: "Planned Event",   icon: "📅" },
  { value: "breakdown", label: "Breakdown",        icon: "🔧" },
  { value: "accident",  label: "Accident",         icon: "⚠️" },
] as const;

const SCALE_OPTIONS = [
  { value: "small",  fullLabel: "Small",  emoji: "🟢", color: "#22c55e", bg: "rgba(34,197,94,0.15)",  border: "rgba(34,197,94,0.4)"  },
  { value: "medium", fullLabel: "Medium", emoji: "🟡", color: "#f59e0b", bg: "rgba(245,158,11,0.15)", border: "rgba(245,158,11,0.4)" },
  { value: "large",  fullLabel: "Large",  emoji: "🔴", color: "#ef4444", bg: "rgba(239,68,68,0.15)",  border: "rgba(239,68,68,0.4)"  },
] as const;

const LAYER_BTNS = [
  { key: "heatmap"   as const, label: "Heat",      icon: "🔥" },
  { key: "hotspots"  as const, label: "Hotspots",  icon: "📍" },
  { key: "corridors" as const, label: "Routes",    icon: "🛣️" },
];

export default function CommandPanel({ form, setForm, loading, error, onSimulate, hasResult, layers, onToggleLayer }: Props) {
  const set = <K extends keyof SimulationForm>(key: K, val: SimulationForm[K]) =>
    setForm(f => ({ ...f, [key]: val }));

  return (
    <aside
      className="absolute left-4 top-4 z-50 flex flex-col glass rounded-2xl overflow-hidden"
      style={{
        width: 310,
        bottom: 72,           /* leave room for status bar */
        boxShadow: "0 8px 40px rgba(0,0,0,0.55), 0 0 0 1px rgba(100,160,255,0.08), inset 0 1px 0 rgba(255,255,255,0.05)",
      }}
    >
      {/* ── Header ─────────────────────────────────── */}
      <div className="flex-shrink-0 px-5 pt-5 pb-4" style={{ borderBottom: "1px solid rgba(100,160,255,0.1)" }}>
        <div className="flex items-center gap-3 mb-3">
          <div className="relative w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0"
            style={{ background: "linear-gradient(135deg,rgba(14,165,233,0.28),rgba(56,189,248,0.1))", border: "1px solid rgba(56,189,248,0.32)", boxShadow: "0 0 18px rgba(14,165,233,0.22)" }}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
              <circle cx="12" cy="12" r="3.5" fill="#38bdf8"/>
              <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z" stroke="#38bdf8" strokeWidth="1.5" strokeDasharray="4 2.5"/>
              <line x1="12" y1="5"    x2="12" y2="7.5"  stroke="#38bdf8" strokeWidth="1.5" strokeLinecap="round"/>
              <line x1="12" y1="16.5" x2="12" y2="19"   stroke="#38bdf8" strokeWidth="1.5" strokeLinecap="round"/>
              <line x1="5"  y1="12"   x2="7.5" y2="12"  stroke="#38bdf8" strokeWidth="1.5" strokeLinecap="round"/>
              <line x1="16.5" y1="12" x2="19" y2="12"   stroke="#38bdf8" strokeWidth="1.5" strokeLinecap="round"/>
            </svg>
            <span className="absolute inset-0 rounded-xl animate-ping opacity-15" style={{ background: "rgba(56,189,248,0.4)" }}/>
          </div>
          <div>
            <h1 className="text-[15px] font-bold text-white leading-tight tracking-tight">Red Light – Green Light</h1>
            <p className="text-[10px] font-semibold tracking-[0.18em] uppercase mt-0.5" style={{ color: "#38bdf8" }}>AI Traffic Command</p>
          </div>
        </div>

        {/* Hint */}
        <div className="flex items-center gap-2 px-3 py-2 rounded-lg" style={{ background: "rgba(56,189,248,0.07)", border: "1px solid rgba(56,189,248,0.12)" }}>
          <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" strokeWidth="2.5" className="flex-shrink-0">
            <circle cx="12" cy="12" r="10"/><path d="M12 8h.01M12 12v4"/>
          </svg>
          <p className="text-[11px] leading-tight" style={{ color: "rgba(200,225,255,0.6)" }}>Click map to drop event pin, then simulate</p>
        </div>
      </div>

      {/* ── Scrollable form ─────────────────────────── */}
      <div className="flex-1 overflow-y-auto min-h-0 px-5 py-4 space-y-4">

        {/* Event Location */}
        <Section label="Event Location">
          <div className="grid grid-cols-2 gap-2 mb-2">
            <Field label="Latitude">
              <input type="number" step={0.0001} value={form.event_lat}
                onChange={e => set("event_lat", parseFloat(e.target.value)||0)}
                className="form-input font-mono text-[12px]"/>
            </Field>
            <Field label="Longitude">
              <input type="number" step={0.0001} value={form.event_lon}
                onChange={e => set("event_lon", parseFloat(e.target.value)||0)}
                className="form-input font-mono text-[12px]"/>
            </Field>
          </div>
          <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg" style={{ background: "rgba(56,189,248,0.06)", border: "1px solid rgba(56,189,248,0.1)" }}>
            <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" strokeWidth="2.5">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>
            </svg>
            <span className="text-[11px] font-mono" style={{ color: "#38bdf8" }}>
              {form.event_lat.toFixed(5)}°N, {form.event_lon.toFixed(5)}°E
            </span>
          </div>
        </Section>

        {/* Schedule */}
        <Section label="Schedule">
          <div className="grid grid-cols-2 gap-2">
            <Field label="Time (HH:MM)">
              <input type="time" value={form.time} onChange={e => set("time", e.target.value)} className="form-input"/>
            </Field>
            <Field label="Day of Month">
              <input type="number" min={1} max={31} value={form.day}
                onChange={e => set("day", Math.min(31, Math.max(1, parseInt(e.target.value)||1)))}
                className="form-input text-center"/>
            </Field>
          </div>
        </Section>

        {/* Event Cause */}
        <Section label="Event Cause">
          <select value={form.event_cause} onChange={e => set("event_cause", e.target.value as SimulationForm["event_cause"])} className="form-input">
            {CAUSE_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.icon} {o.label}</option>)}
          </select>
        </Section>

        {/* Scale */}
        <Section label="Event Scale">
          <div className="grid grid-cols-3 gap-2">
            {SCALE_OPTIONS.map(o => (
              <button key={o.value} onClick={() => set("scale", o.value)}
                className="py-2.5 rounded-xl text-xs font-bold tracking-wide transition-all duration-200"
                style={form.scale === o.value
                  ? { background: o.bg, color: o.color, border: `1px solid ${o.border}`, boxShadow: `0 0 14px ${o.bg}` }
                  : { background: "rgba(255,255,255,0.04)", color: "rgba(200,220,255,0.4)", border: "1px solid rgba(100,140,200,0.1)" }}>
                <span className="block text-base leading-none mb-0.5">{o.emoji}</span>
                {o.fullLabel}
              </button>
            ))}
          </div>
        </Section>

        {/* Road Closure */}
        <div className="flex items-center justify-between py-0.5">
          <div>
            <p className="text-[13px] font-semibold" style={{ color: "rgba(220,235,255,0.85)" }}>Road Closure</p>
            <p className="text-[11px] mt-0.5" style={{ color: "rgba(160,185,220,0.5)" }}>Shuts arterial routes</p>
          </div>
          <button onClick={() => set("requires_road_closure", !form.requires_road_closure)}
            className="relative w-12 h-6 rounded-full transition-all duration-250 flex-shrink-0"
            style={{
              background: form.requires_road_closure ? "linear-gradient(to right,#0ea5e9,#38bdf8)" : "rgba(255,255,255,0.08)",
              border: `1px solid ${form.requires_road_closure ? "rgba(56,189,248,0.5)" : "rgba(255,255,255,0.1)"}`,
              boxShadow: form.requires_road_closure ? "0 0 14px rgba(14,165,233,0.4)" : "none",
            }}>
            <span className="absolute top-0.5 left-0.5 w-5 h-5 rounded-full bg-white shadow-md transition-transform duration-250"
              style={{ transform: form.requires_road_closure ? "translateX(24px)" : "translateX(0)" }}/>
          </button>
        </div>

        {/* ── Layer Controls ─── */}
        {hasResult && (
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.15em] mb-2" style={{ color: "rgba(100,160,255,0.5)" }}>Map Layers</p>
            <div className="grid grid-cols-3 gap-1.5">
              {LAYER_BTNS.map(({ key, label, icon }) => (
                <button key={key} onClick={() => onToggleLayer(key)}
                  className="flex flex-col items-center gap-1 py-2 rounded-xl text-[10px] font-semibold transition-all duration-200"
                  style={layers[key]
                    ? { background: "rgba(56,189,248,0.15)", color: "#38bdf8", border: "1px solid rgba(56,189,248,0.35)" }
                    : { background: "rgba(255,255,255,0.04)", color: "rgba(180,200,240,0.4)", border: "1px solid rgba(100,140,200,0.08)" }}>
                  <span className="text-base leading-none">{icon}</span>
                  {label}
                </button>
              ))}
            </div>
          </div>
        )}

        <div style={{ borderTop: "1px solid rgba(100,140,200,0.08)" }}/>
      </div>

      {/* ── Error ───────────────────────────────────── */}
      {error && (
        <div className="mx-4 mb-3 px-3 py-2 rounded-xl text-[11px] leading-relaxed flex items-start gap-2"
          style={{ background: "rgba(239,68,68,0.09)", border: "1px solid rgba(239,68,68,0.22)", color: "#fca5a5" }}>
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="flex-shrink-0 mt-0.5">
            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
            <line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>
          </svg>
          {error}
        </div>
      )}

      {/* ── CTA ─────────────────────────────────────── */}
      <div className="flex-shrink-0 px-4 pb-4 pt-2">
        <button onClick={onSimulate} disabled={loading}
          className="w-full relative overflow-hidden rounded-xl py-3.5 text-sm font-bold tracking-wide transition-all disabled:opacity-50 disabled:cursor-not-allowed btn-glow"
          style={{
            background: loading ? "rgba(14,165,233,0.2)" : "linear-gradient(135deg,#0ea5e9 0%,#38bdf8 50%,#0284c7 100%)",
            color: "#fff",
            border: "1px solid rgba(56,189,248,0.4)",
          }}>
          <span className="relative flex items-center justify-center gap-2.5">
            {loading
              ? <><span className="spinner"/><span style={{ color: "rgba(200,235,255,0.8)" }}>Simulating…</span></>
              : <><svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><polygon points="5 3 19 12 5 21 5 3"/></svg>Simulate Traffic Impact</>}
          </span>
        </button>
      </div>
    </aside>
  );
}

function Section({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <p className="text-[10px] font-bold uppercase tracking-[0.15em] mb-2" style={{ color: "rgba(100,160,255,0.5)" }}>{label}</p>
      {children}
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-[10px] mb-1.5" style={{ color: "rgba(160,190,230,0.55)" }}>{label}</label>
      {children}
    </div>
  );
}
