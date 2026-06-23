export interface SimulationForm {
  event_lat: number;
  event_lon: number;
  time: string;
  day: number;
  event_cause: "unplanned" | "planned" | "breakdown" | "accident";
  scale: "small" | "medium" | "large";
  requires_road_closure: boolean;
}

export interface HeatmapPoint {
  position: [number, number];
  weight: number;
}

export interface PredictResponse {
  event_epicenter: [number, number];
  heatmap_data: HeatmapPoint[];
}

export interface SimulationRecord {
  id: string;
  timestamp: Date;
  form: SimulationForm;
  result: PredictResponse;
  maxImpact: number;
  affectedRadius: number;
}
