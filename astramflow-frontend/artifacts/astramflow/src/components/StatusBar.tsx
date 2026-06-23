import { useState, useEffect } from "react";

interface Props {
  lat: number;
  lon: number;
  hasResult: boolean;
  simCount: number;
}

export default function StatusBar({ lat, lon, hasResult, simCount }: Props) {
  const [time, setTime] = useState(() => new Date());

  useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  const timeStr = time.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const dateStr = time.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });

  return (
    <div className="absolute bottom-4 left-1/2 -translate-x-1/2 z-50 glass rounded-full px-5 py-2.5 flex items-center gap-5"
      style={{ boxShadow: "0 4px 24px rgba(0,0,0,0.4)" }}>

      {/* Live dot */}
      <div className="flex items-center gap-2">
        <span className="relative flex h-2 w-2">
          <span className={`absolute animate-ping inline-flex h-full w-full rounded-full opacity-70 ${hasResult ? "bg-red-400" : "bg-emerald-400"}`} />
          <span className={`relative inline-flex rounded-full h-2 w-2 ${hasResult ? "bg-red-400" : "bg-emerald-400"}`} />
        </span>
        <span className={`text-[11px] font-bold tracking-widest uppercase ${hasResult ? "text-red-400" : "text-emerald-400"}`}>
          {hasResult ? "Alert Active" : "Monitoring"}
        </span>
      </div>

      <Sep />

      {/* Coordinates */}
      <div className="flex items-center gap-1.5">
        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" strokeWidth="2.5">
          <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
          <circle cx="12" cy="10" r="3" />
        </svg>
        <span className="text-[11px] font-mono" style={{ color: "#7dd3fc" }}>
          {lat.toFixed(4)}°N, {lon.toFixed(4)}°E
        </span>
      </div>

      <Sep />

      {/* Time */}
      <div className="flex items-center gap-1.5">
        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="rgba(140,175,220,0.6)" strokeWidth="2">
          <circle cx="12" cy="12" r="10" /><path d="M12 6v6l4 2" />
        </svg>
        <span className="text-[11px] font-mono" style={{ color: "rgba(200,220,255,0.65)" }}>
          {timeStr}
        </span>
        <span className="text-[11px]" style={{ color: "rgba(140,170,215,0.4)" }}>{dateStr}</span>
      </div>

      {simCount > 0 && (
        <>
          <Sep />
          <div className="flex items-center gap-1.5">
            <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="#a78bfa" strokeWidth="2">
              <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
            </svg>
            <span className="text-[11px] font-mono" style={{ color: "#c4b5fd" }}>
              {simCount} run{simCount !== 1 ? "s" : ""}
            </span>
          </div>
        </>
      )}

      <Sep />

      {/* Zone */}
      <span className="text-[11px]" style={{ color: "rgba(140,175,220,0.5)" }}>
        <span style={{ color: "#7dd3fc" }}>Bengaluru</span>
        {" "}· Urban Grid
      </span>
    </div>
  );
}

function Sep() {
  return <div className="w-px h-3.5 rounded-full" style={{ background: "rgba(100,140,200,0.2)" }} />;
}
