import { useEffect, useRef } from "react";
import { useMap } from "react-leaflet";
import L from "leaflet";
import type { HeatmapPoint } from "@/types";

interface Props {
  data: HeatmapPoint[];
  showHeatmap: boolean;
  showHotspots: boolean;
  showCorridors: boolean;
  epicenter: [number, number] | null; // [lon, lat]
}

export default function HeatmapCanvas({ data, showHeatmap, showHotspots, showCorridors, epicenter }: Props) {
  const map = useMap();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const animFrameRef = useRef<number>(0);
  const hotspotGroupRef = useRef<L.LayerGroup | null>(null);
  const epicenterGroupRef = useRef<L.LayerGroup | null>(null);
  const startRef = useRef<number>(performance.now());

  // ── Canvas heatmap + corridors ──────────────────────────
  useEffect(() => {
    const container = map.getContainer();

    let canvas = container.querySelector<HTMLCanvasElement>("#heatmap-canvas");
    if (!canvas) {
      canvas = document.createElement("canvas");
      canvas.id = "heatmap-canvas";
      canvas.style.cssText = "position:absolute;top:0;left:0;pointer-events:none;z-index:400;mix-blend-mode:screen;";
      container.appendChild(canvas);
    }
    canvasRef.current = canvas;

    const resize = () => {
      if (!canvasRef.current) return;
      const r = container.getBoundingClientRect();
      canvasRef.current.width = r.width;
      canvasRef.current.height = r.height;
    };
    resize();

    // Sorted for layering
    const sorted = [...data].sort((a, b) => a.weight - b.weight);

    // Top corridors: pairs of nearby high-weight points
    const heavy = data.filter(d => d.weight > 0.5).sort((a, b) => b.weight - a.weight).slice(0, 20);

    startRef.current = performance.now();

    const draw = (elapsed: number) => {
      const cvs = canvasRef.current;
      if (!cvs) return;
      const ctx = cvs.getContext("2d");
      if (!ctx) return;
      ctx.clearRect(0, 0, cvs.width, cvs.height);

      const t = Math.min(elapsed / 900, 1);
      const alpha = 1 - Math.pow(1 - t, 3); // ease-out cubic

      // ── Corridor lines ──────────────────────────────────
      if (showCorridors && heavy.length >= 2) {
        const dashOffset = (elapsed / 40) % 30;
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        for (let i = 0; i < Math.min(heavy.length - 1, 14); i++) {
          const a = heavy[i];
          const b = heavy[i + 1];
          const pa = map.latLngToContainerPoint([a.position[1], a.position[0]]);
          const pb = map.latLngToContainerPoint([b.position[1], b.position[0]]);
          const dist = Math.hypot(pb.x - pa.x, pb.y - pa.y);
          if (dist < 20 || dist > 800) continue;

          const midWeight = (a.weight + b.weight) / 2;
          let strokeColor: string;
          if (midWeight > 0.75) strokeColor = `rgba(255,40,40,${0.65 * alpha})`;
          else if (midWeight > 0.5) strokeColor = `rgba(255,140,0,${0.6 * alpha})`;
          else strokeColor = `rgba(130,255,80,${0.55 * alpha})`;

          ctx.beginPath();
          ctx.setLineDash([14, 10]);
          ctx.lineDashOffset = -dashOffset;
          ctx.moveTo(pa.x, pa.y);
          ctx.lineTo(pb.x, pb.y);
          ctx.strokeStyle = strokeColor;
          ctx.lineWidth = 2.5 + midWeight * 2;
          ctx.lineCap = "round";
          ctx.stroke();

          // Outer glow
          ctx.beginPath();
          ctx.setLineDash([]);
          ctx.moveTo(pa.x, pa.y);
          ctx.lineTo(pb.x, pb.y);
          const glowColor = midWeight > 0.75
            ? `rgba(255,40,40,${0.12 * alpha})`
            : `rgba(255,160,0,${0.1 * alpha})`;
          ctx.strokeStyle = glowColor;
          ctx.lineWidth = 18;
          ctx.stroke();
        }
        ctx.restore();
      }

      // ── Heatmap blobs ───────────────────────────────────
      if (showHeatmap) {
        sorted.forEach(({ position, weight }) => {
          const [lon, lat] = position;
          const pt = map.latLngToContainerPoint([lat, lon]);
          const r = 62 * (0.55 + weight * 0.75);

          let c1: string, c2: string, c3: string;
          const a1 = 0.93 * alpha;
          const a2 = 0.48 * alpha;

          if (weight < 0.25)      { c1 = `rgba(34,220,100,${a1})`;  c2 = `rgba(34,197,94,${a2})`;   c3 = "rgba(34,197,94,0)"; }
          else if (weight < 0.45) { c1 = `rgba(130,255,40,${a1})`;  c2 = `rgba(100,220,20,${a2})`;  c3 = "rgba(100,220,20,0)"; }
          else if (weight < 0.62) { c1 = `rgba(255,230,0,${a1})`;   c2 = `rgba(255,200,0,${a2})`;   c3 = "rgba(255,200,0,0)"; }
          else if (weight < 0.78) { c1 = `rgba(255,130,0,${a1})`;   c2 = `rgba(255,80,0,${a2})`;    c3 = "rgba(255,80,0,0)"; }
          else                     { c1 = `rgba(255,25,40,${a1})`;   c2 = `rgba(200,0,40,${a2})`;    c3 = "rgba(200,0,40,0)"; }

          ctx.globalCompositeOperation = "lighter";

          // Core
          const core = ctx.createRadialGradient(pt.x, pt.y, 0, pt.x, pt.y, r * 0.38);
          core.addColorStop(0, c1); core.addColorStop(1, c2);
          ctx.fillStyle = core;
          ctx.beginPath(); ctx.arc(pt.x, pt.y, r * 0.38, 0, Math.PI * 2); ctx.fill();

          // Bloom
          const bloom = ctx.createRadialGradient(pt.x, pt.y, 0, pt.x, pt.y, r);
          bloom.addColorStop(0, c2); bloom.addColorStop(0.42, c2); bloom.addColorStop(1, c3);
          ctx.fillStyle = bloom;
          ctx.beginPath(); ctx.arc(pt.x, pt.y, r, 0, Math.PI * 2); ctx.fill();
        });
      }
    };

    const loop = (ts: number) => {
      draw(ts - startRef.current);
      animFrameRef.current = requestAnimationFrame(loop);
    };
    animFrameRef.current = requestAnimationFrame(loop);

    const redraw = () => { /* loop handles it */ };
    map.on("move zoom resize", redraw);

    return () => {
      cancelAnimationFrame(animFrameRef.current);
      map.off("move zoom resize", redraw);
      canvas?.remove();
    };
  }, [data, map, showHeatmap, showCorridors]);

  // ── Hotspot Markers ─────────────────────────────────────
  useEffect(() => {
    if (hotspotGroupRef.current) { hotspotGroupRef.current.remove(); hotspotGroupRef.current = null; }
    if (!showHotspots) return;

    const top = [...data].sort((a, b) => b.weight - a.weight).slice(0, 6);
    const g = L.layerGroup();

    top.forEach(({ position, weight }, i) => {
      const [lon, lat] = position;
      const rank = i + 1;

      const color = weight > 0.75 ? "#ef4444"
        : weight > 0.5 ? "#f97316"
        : weight > 0.3 ? "#eab308" : "#22c55e";

      const size = Math.max(28, 44 - i * 3);

      const icon = L.divIcon({
        className: "",
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
        html: `
          <div style="
            width:${size}px;height:${size}px;border-radius:50%;
            background:${color}22;border:2px solid ${color};
            display:flex;align-items:center;justify-content:center;
            font-size:11px;font-weight:800;color:${color};
            box-shadow:0 0 14px ${color}66, 0 0 30px ${color}33;
            font-family:Inter,sans-serif;
            position:relative;
          ">
            <div style="
              position:absolute;inset:-5px;border-radius:50%;border:1.5px solid ${color}44;
              animation:hotspot-ring 1.8s ease-out ${i * 0.3}s infinite;
            "></div>
            ${rank}
          </div>`,
      });

      const label = weight > 0.75 ? "CRITICAL" : weight > 0.5 ? "SEVERE" : weight > 0.3 ? "MODERATE" : "LOW";

      L.marker([lat, lon], { icon })
        .bindTooltip(`<div style="font-family:Inter,sans-serif;font-size:11px;font-weight:700;color:${color};padding:2px 6px;background:#0d1b35;border:1px solid ${color}44;border-radius:6px;">#${rank} ${label} — ${(weight * 100).toFixed(0)}%</div>`, {
          permanent: false, direction: "top", offset: [0, -size / 2 - 4], opacity: 1,
          className: "leaflet-hotspot-tooltip",
        })
        .addTo(g);
    });

    g.addTo(map);
    hotspotGroupRef.current = g;

    return () => { g.remove(); };
  }, [data, map, showHotspots]);

  // ── Epicenter Pulse ─────────────────────────────────────
  useEffect(() => {
    if (epicenterGroupRef.current) { epicenterGroupRef.current.remove(); epicenterGroupRef.current = null; }
    if (!epicenter) return;

    const [lon, lat] = epicenter;
    const g = L.layerGroup();

    const pulseIcon = L.divIcon({
      className: "",
      iconSize: [60, 60],
      iconAnchor: [30, 30],
      html: `
        <div style="width:60px;height:60px;position:relative;display:flex;align-items:center;justify-content:center;">
          <div style="position:absolute;inset:0;border-radius:50%;border:2px solid rgba(239,68,68,0.8);animation:epicenter-pulse 1.2s ease-out infinite;"></div>
          <div style="position:absolute;inset:8px;border-radius:50%;border:1.5px solid rgba(239,68,68,0.5);animation:epicenter-pulse 1.2s ease-out 0.4s infinite;"></div>
          <div style="width:14px;height:14px;border-radius:50%;background:#ef4444;box-shadow:0 0 20px #ef4444,0 0 40px rgba(239,68,68,0.5);"></div>
        </div>`,
    });

    L.marker([lat, lon], { icon: pulseIcon }).addTo(g);
    g.addTo(map);
    epicenterGroupRef.current = g;

    return () => { g.remove(); };
  }, [epicenter, map]);

  return null;
}
