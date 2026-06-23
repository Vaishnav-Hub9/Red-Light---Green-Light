# 🚦 Red Light - Green Light: Predictive Event-Driven Congestion Mapping

**Gridlock Hackathon 2.0 - Prototype Phase Submission**
**Theme:** Theme 2 - Poor Visibility on Parking/Event-Induced Congestion

---

## 📖 Overview

Traffic enforcement today is fundamentally reactive. When planned events (e.g., political rallies, festivals) or unplanned events (e.g., vehicle breakdowns, accidents) occur, authorities typically deploy resources based on intuition rather than data. By the time traffic marshals arrive, the surrounding intersections are already in severe gridlock.

**Red Light - Green Light** is a real-time, predictive AI command center built to solve this exact visibility gap. 

By fusing historical traffic baselines with real-time event triggers, our system allows command center operators to predict and visualize the exact spatial impact of an event *before* the gridlock occurs. It highlights the "Red Lights" (intersections guaranteed to fail due to spillover) so authorities can proactively reroute cars down the "Green Lights" (viable alternative corridors).

---

## 🧠 The AI Engine (Data Fusion Strategy)

To achieve micro-level spatial accuracy, we fused the two datasets provided for this hackathon:
1. **The Baseline (Historical):** We trained an ultra-fast **XGBoost** model on the 7M+ row historical dataset. It uses cyclic sine/cosine time encoding to understand the exact baseline traffic demand for any geohash coordinate at any minute of the week.
2. **The Catalyst (Astram Events):** We engineered a deterministic "Event Multiplier Engine" based on the Astram event data. 
3. **The Physics:** When an event is logged, the engine applies an exponential spatial decay function. For example, a "large scale, unplanned road closure" triggers a 6x traffic multiplier at the epicenter that mathematically decays over a 3-kilometer radius.

---

## 🛠️ System Architecture & Tech Stack

This prototype is a highly optimized, full-stack application designed to run on standard government-issue hardware without requiring heavy WebGL rendering.

### The Backend (AI API)
*   **Data Processing:** `Pandas` and `NumPy` for mathematical spatial/temporal feature encoding.
*   **Machine Learning:** `XGBoost` and `scikit-learn` (for robust encoders/scalers), serialized via `Joblib`.
*   **API Layer:** `FastAPI` (Python) handles the complex spatial-grid math. It generates a 300+ point coordinate matrix and calculates the demand multiplier in under 200 milliseconds.

### The Frontend (Command Center)
*   **Interactive Mapping:** Built on `React 18`, `Vite`, and `TypeScript`. Utilizes `Leaflet` + `react-leaflet` with CARTO Voyager raster tiles for lightweight, hardware-independent rendering.
*   **Data Visualization:** Custom `HTML5 Canvas` engine utilizing `mix-blend-mode: screen` for glowing neon heatmap blobs and animated dashed corridors.
*   **State & Validation:** API integration via native `fetch` with `Zod` for strict runtime type validation.
*   **UI/UX:** A bespoke glassmorphism design system powered by `Tailwind CSS v4`.

---

## 🚀 How to Run Locally

### 1. Start the FastAPI Backend
Ensure you have Python installed. The backend requires the pre-trained `.joblib` models to function.
```bash
# Clone the repository and navigate to the root directory
cd dataset

# Install Python dependencies
pip install fastapi uvicorn pandas numpy xgboost scikit-learn joblib

# Start the API server
python -m uvicorn main:app --reload
```
*The backend will be live at `http://127.0.0.1:8000`*

### 2. Start the React Frontend
Open a **second** terminal window and navigate to the frontend directory. Ensure you have Node.js and `pnpm` installed.
```bash
# Navigate to the frontend directory
cd astramflow-frontend/artifacts/astramflow

# Install Node dependencies (Use standard npm as package.json has been localized)
npm install

# Start the Vite development server
npm run dev
```
*The command center dashboard will be live at `http://localhost:5173`*

---

## 🎥 Usage Guide

1. Open the frontend dashboard in your browser.
2. Click anywhere on the map of Bengaluru to simulate an event epicenter.
3. Use the left-hand command panel to configure the event details (e.g., Unplanned, Medium Scale, Road Closure = True).
4. Click **"Simulate Traffic Impact"**.
5. Watch as the FastAPI backend instantly calculates the 3km impact radius and the HTML5 Canvas engine renders the hyper-local congestion heatmap.
