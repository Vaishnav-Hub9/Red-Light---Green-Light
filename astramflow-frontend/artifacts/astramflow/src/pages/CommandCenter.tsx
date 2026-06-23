import { useState, useRef, useCallback } from "react";
import MapView, { type MapViewRef } from "@/components/MapView";
import CommandPanel from "@/components/CommandPanel";
import AnalyticsOverlay from "@/components/AnalyticsOverlay";
import StatusBar from "@/components/StatusBar";
import SimulationHistory from "@/components/SimulationHistory";
import TopInfoBar from "@/components/TopInfoBar";
import type { PredictResponse, SimulationForm, SimulationRecord } from "@/types";

function haversine(lat1: number, lon1: number, lat2: number, lon2: number) {
  const R = 6371;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos((lat1 * Math.PI) / 180) * Math.cos((lat2 * Math.PI) / 180) * Math.sin(dLon / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

export default function CommandCenter() {
  const [form, setForm] = useState<SimulationForm>({
    event_lat: 12.9716, event_lon: 77.5946,
    time: "08:30", day: new Date().getDate(),
    event_cause: "unplanned", scale: "medium",
    requires_road_closure: false,
  });
  const [loading, setLoading]       = useState(false);
  const [result, setResult]         = useState<PredictResponse | null>(null);
  const [error, setError]           = useState<string | null>(null);
  const [clickMarker, setClickMarker] = useState<[number, number] | null>(null);
  const [history, setHistory]       = useState<SimulationRecord[]>([]);
  const [layers, setLayers]         = useState({ heatmap: true, hotspots: true, corridors: true });
  const mapRef = useRef<MapViewRef>(null);

  const handleMapClick = useCallback((lat: number, lon: number) => {
    setForm(f => ({ ...f, event_lat: parseFloat(lat.toFixed(6)), event_lon: parseFloat(lon.toFixed(6)) }));
    setClickMarker([lat, lon]);
  }, []);

  const toggleLayer = useCallback((k: "heatmap" | "hotspots" | "corridors") => {
    setLayers(l => ({ ...l, [k]: !l[k] }));
  }, []);

  const handleSimulate = async () => {
    setLoading(true);
    setError(null);
    try {
      const res  = await fetch("http://localhost:8000/predict_event_impact", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(form) });
      const data = await res.json();
      if (!res.ok) { setError(data?.detail ?? `Server error ${res.status}`); return; }

      const response = data as PredictResponse;
      setResult(response);
      setLayers({ heatmap: true, hotspots: true, corridors: true }); // reset layers on new sim

      const weights   = response.heatmap_data.map(p => p.weight);
      const maxImpact = Math.max(...weights);
      const [eLon, eLat] = response.event_epicenter;
      let maxRadius = 0;
      response.heatmap_data.forEach(({ position }) => {
        const d = haversine(eLat, eLon, position[1], position[0]);
        if (d > maxRadius) maxRadius = d;
      });

      setHistory(h => [{ id: crypto.randomUUID(), timestamp: new Date(), form: { ...form }, result: response, maxImpact, affectedRadius: maxRadius }, ...h].slice(0, 12));

      if (mapRef.current) mapRef.current.flyTo(response.event_epicenter[1], response.event_epicenter[0]);
    } catch (e) {
      setError(`Connection failed: ${e instanceof Error ? e.message : "Unknown"}. Ensure FastAPI (port 8000) is running.`);
    } finally {
      setLoading(false);
    }
  };

  const handleReplay = (rec: SimulationRecord) => {
    setForm({ ...rec.form });
    setResult(rec.result);
    setClickMarker([rec.form.event_lat, rec.form.event_lon]);
    setLayers({ heatmap: true, hotspots: true, corridors: true });
    mapRef.current?.flyTo(rec.result.event_epicenter[1], rec.result.event_epicenter[0]);
  };

  const epicenter: [number, number] | null = result
    ? [result.event_epicenter[0], result.event_epicenter[1]]
    : null;

  return (
    <div className="relative w-screen h-screen overflow-hidden" style={{ background: "#0b1929" }}>
      <div className="scan-line"/>

      <MapView
        ref={mapRef}
        heatmapData={result?.heatmap_data ?? null}
        onMapClick={handleMapClick}
        clickMarker={clickMarker}
        epicenter={epicenter}
        layers={layers}
      />

      {/* Left panel */}
      <CommandPanel
        form={form} setForm={setForm}
        loading={loading} error={error}
        onSimulate={handleSimulate}
        hasResult={!!result}
        layers={layers}
        onToggleLayer={toggleLayer}
      />

      {/* Top info bar after simulation */}
      {result && <TopInfoBar data={result}/>}

      {/* Right analytics */}
      {result && <AnalyticsOverlay data={result}/>}

      {/* Simulation history */}
      <SimulationHistory history={history} onReplay={handleReplay} onClear={() => setHistory([])}/>

      {/* Status bar */}
      <StatusBar lat={form.event_lat} lon={form.event_lon} hasResult={!!result} simCount={history.length}/>
    </div>
  );
}
