import { forwardRef, useImperativeHandle, useRef, useEffect } from "react";
import { MapContainer, TileLayer, useMap } from "react-leaflet";
import L from "leaflet";
import type { HeatmapPoint } from "@/types";
import HeatmapCanvas from "./HeatmapCanvas";

export interface MapViewRef {
  flyTo: (lat: number, lon: number) => void;
}

interface MapViewProps {
  heatmapData: HeatmapPoint[] | null;
  onMapClick: (lat: number, lon: number) => void;
  clickMarker: [number, number] | null;
  epicenter: [number, number] | null;
  layers: { heatmap: boolean; hotspots: boolean; corridors: boolean };
}

function MapController({ flyRef, onMapClick, clickMarker }: {
  flyRef: React.MutableRefObject<((lat: number, lon: number) => void) | null>;
  onMapClick: (lat: number, lon: number) => void;
  clickMarker: [number, number] | null;
}) {
  const map = useMap();
  const markerGroupRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    flyRef.current = (lat, lon) => map.flyTo([lat, lon], 14, { duration: 1.8, easeLinearity: 0.2 });
  }, [map, flyRef]);

  useEffect(() => {
    const handler = (e: L.LeafletMouseEvent) => onMapClick(e.latlng.lat, e.latlng.lng);
    map.on("click", handler);
    return () => { map.off("click", handler); };
  }, [map, onMapClick]);

  useEffect(() => {
    if (markerGroupRef.current) { markerGroupRef.current.remove(); markerGroupRef.current = null; }
    if (!clickMarker) return;
    const [lat, lon] = clickMarker;
    const g = L.layerGroup();
    L.circleMarker([lat, lon], { radius: 22, color: "rgba(56,189,248,0.45)", fillColor: "rgba(56,189,248,0.06)", fillOpacity: 1, weight: 1 }).addTo(g);
    L.circleMarker([lat, lon], { radius: 12, color: "rgba(56,189,248,0.8)",  fillColor: "rgba(56,189,248,0.12)", fillOpacity: 1, weight: 1.5 }).addTo(g);
    L.circleMarker([lat, lon], { radius: 5,  color: "#ffffff", fillColor: "#38bdf8", fillOpacity: 1, weight: 2 }).addTo(g);
    g.addTo(map);
    markerGroupRef.current = g;
    return () => { g.remove(); };
  }, [clickMarker, map]);

  return null;
}

const MapView = forwardRef<MapViewRef, MapViewProps>(
  ({ heatmapData, onMapClick, clickMarker, epicenter, layers }, ref) => {
    const flyRef = useRef<((lat: number, lon: number) => void) | null>(null);
    useImperativeHandle(ref, () => ({ flyTo: (lat, lon) => flyRef.current?.(lat, lon) }));

    return (
      <div className="absolute inset-0 z-0">
        <MapContainer
          center={[12.9716, 77.5946]}
          zoom={12}
          zoomControl={true}
          style={{ width: "100%", height: "100%", background: "#e8e0d8" }}
          attributionControl={false}
        >
          <TileLayer
            url="https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png"
            attribution="" maxZoom={20} subdomains="abcd"
          />
          <MapController flyRef={flyRef} onMapClick={onMapClick} clickMarker={clickMarker} />
          {heatmapData && (
            <HeatmapCanvas
              data={heatmapData}
              showHeatmap={layers.heatmap}
              showHotspots={layers.hotspots}
              showCorridors={layers.corridors}
              epicenter={epicenter}
            />
          )}
        </MapContainer>
      </div>
    );
  }
);

MapView.displayName = "MapView";
export default MapView;
