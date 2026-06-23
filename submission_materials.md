# Hackathon Submission Deliverables

## 1. Title
**AstramFlow: Spatio-Temporal AI for Event-Driven Congestion Mapping**

## 2. Description
AstramFlow is a real-time, predictive command center built for urban traffic enforcement. 

**The Problem:** Traditional traffic management is reactive. When a planned event (political rally) or an unplanned event (breakdown, accident) occurs, authorities deploy resources based on intuition, leading to severe localized gridlock.

**Our Solution:** 
We fused two massive datasets: Historical Spatio-Temporal Traffic Demand (7M+ rows) and the newly provided Astram Event Dataset (8K+ rows). By training a custom XGBoost spatial forecasting model, AstramFlow calculates the underlying "Base Traffic Demand" for any geohash in Bengaluru at any specific minute of the day. 

When an event is logged into the system (via our React frontend), the FastAPI backend dynamically calculates a localized "Event Impact Multiplier" based on the event's exact taxonomy (`requires_road_closure`, `event_cause`). The model applies a spatial exponential decay function radiating outward from the epicenter, instantly generating a high-definition predictive heatmap rendered via Deck.gl. 

**Key Features:**
- **Zero-Leakage ML:** Utilized mathematically pure continuous sine/cosine cyclical time encoding and precise Latitude/Longitude geohash decoding.
- **Dynamic Spatial Decay:** Predicts exact congestion bleed into adjacent intersections.
- **Targeted Diversions:** By mapping the heat grid, the system visually recommends adjacent low-demand corridors for traffic diversion.
- **Tech Stack:** React, Deck.gl (Frontend) | FastAPI, XGBoost, Pandas (Backend).

## 3. Video URL
*(Action Required: Record a 60-90 second screen recording of you clicking the map, dropping an event, and showing the Deck.gl heatmap blooming. Upload it to YouTube as Unlisted and paste the link here.)*

## 4. Presentation PPT (Slide Outline)
- **Slide 1: Title Slide** - "AstramFlow: Predictive Event Congestion Mapping" + Team Name.
- **Slide 2: The Problem** - "Enforcement is reactive. Event impact isn't quantified in advance."
- **Slide 3: The Data Fusion** - Explain how you combined Round 1 Traffic Data with Round 2 Astram Event Data to create a super-model.
- **Slide 4: The AI Architecture** - Diagram showing: `React UI` -> `FastAPI payload` -> `XGBoost Base Prediction + Astram Impact Multiplier` -> `Deck.gl Heatmap`.
- **Slide 5: Working Demo / Screenshots** - High contrast screenshots of your dark-mode Deck.gl map showing the green/red heat grid.
- **Slide 6: Business Value** - "Proactive Deployment, Targeted Diversions, Data-Driven Enforcement."

## 5. Link of Working Demo
*(Action Required: Deploy your React app to Vercel and your FastAPI backend to Render. Paste the Vercel link here.)*

## 6. Repo URL
*(Action Required: Push your code to GitHub. Make it public. Paste the link here.)*

## 7. Source Code File & Instructions to Run
*(You will zip the folder containing `main.py`, `train_api_model.py`, `requirements.txt`, `xgb_model.joblib`, and `encoders.joblib` and upload it. Provide these instructions in the form):*

**How to run the AI Backend locally:**
1. **Prerequisites**: Python 3.9+ installed.
2. **Install Dependencies**: Open terminal in the project directory and run:
   ```bash
   pip install -r requirements.txt
   ```
3. **Start the FastAPI Server**:
   ```bash
   python -m uvicorn main:app --reload
   ```
4. **Test the API**: Open your browser to `http://127.0.0.0:8000/docs` to see the Swagger UI. You can test the `/predict_event_impact` POST endpoint directly from there.
5. **Connect Frontend**: The React app should send POST requests to `http://localhost:8000/predict_event_impact` with the `event_lat`, `event_lon`, `time`, `day`, `event_cause`, `requires_road_closure`, and `scale`. It will return an array of heatmap weights for Deck.gl.
