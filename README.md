# AgroMind Local AI — 100% Offline E-Agriculture Local API & Search Engine

**Course:** `CSC 4121` Artificial Intelligence · ICT University, Yaoundé  
**Location:** `C:\Users\Engr  CREEDO\Desktop\ONE BIG A\AI\AgroMind-Offline-AI`  
**Connectivity Required:** **NONE (100% Offline Local REST API, Local SQLite DB, Local ML & Zero-CDN UI)**

---

## Core Explainable AI Capabilities

1. **Farm-to-Market Search Benchmark (`agromind/search/algorithms.py`):**
   - Implements **`BFS`**, **`Uniform-Cost Search (UCS)`**, **`Greedy Best-First`**, and **`A* Search`** from scratch on a 14-hub Cameroon agricultural road graph (`data/agro_network.json`) using an **admissible Haversine straight-line heuristic $h(n)$** and dry/rainy-season road penalties.
2. **State-Space `A*` Crop Recovery Action Planner (`agromind/search/planner.py`):**
   - Searches combinations of organic and conventional farming actions to move a field from infected/nutrient-poor/dry states to a healthy harvestable state at **minimum FCFA cost** under a farmer's budget.
3. **White-Box Forward-Chaining Pest & Disease Expert System (`agromind/expert/engine.py`):**
   - Evaluates 14 Cameroonian crop diagnostic `IF-THEN` rules (`data/disease_rules.json`) with certainty factors, organic/chemical remedies, prevention advice, and a **full step-by-step reasoning trace**.
4. **Interpretable Offline ML Crop Recommender (`agromind/ml/recommender.py`):**
   - Trains a **Decision Tree** and **KNN** locally on 300 Cameroon agro-climate profiles (`data/crop_soil_dataset.csv`, 10 crops) with 5-fold cross-validation and prints the **exact Decision Tree split path** behind every recommendation.
5. **Local REST API & Offline SQLite History (`agromind/api/server.py`, `agromind/storage/db.py`):**
   - Serves `http://127.0.0.1:8000` (Dashboard + REST JSON API + `/openapi.json`) with zero external web-server dependencies.

---

## Quick Start (Zero Internet Required)

```powershell
# 1. Start the Local Offline API & Interactive Dashboard (http://127.0.0.1:8000)
python -m agromind --host 127.0.0.1 --port 8000 --open-browser

# Or double-click:
.\Start-AgroMind-Local.bat

# 2. Call the Local API directly from any terminal / Postman / mobile client on LAN:
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/search/route -ContentType "application/json" -Body '{"start":"Nkambe","goal":"Douala","season":"rainy"}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/diagnose -ContentType "application/json" -Body '{"crop":"maize","symptoms":["ragged_leaf_holes","sawdust_frass_in_whorl"]}'
```
