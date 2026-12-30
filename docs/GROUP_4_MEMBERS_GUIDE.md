# CSC 4121 AI Exam — 4-Member Task Division & Oral Defense Guide

**Project:** **AgroMind Local AI** (100% Offline E-Agriculture Local API + Search Algorithms + Explainable AI)

---

## 1. Equal 4-Person Engineering Split & Git Branch Strategy

| Member | Role & Git Branch | Owned Files | Oral Defense Focus (3–4 min each) |
| :--- | :--- | :--- | :--- |
| **Member 1** *(Lead)* | **System Architect, Local API & SQLite Lead** <br/>`feat/api-and-storage` | `agromind/api/server.py`<br/>`agromind/storage/db.py`<br/>`agromind/__main__.py` | Explains the **Layered Offline Architecture**, why the local REST API works with zero internet, OpenAPI 3.1 contract (`/openapi.json`), and SQLite persistence (`data/agromind_history.db`). |
| **Member 2** | **Search Algorithms & State-Space Planner Lead** <br/>`feat/search-algorithms` | `agromind/search/graph.py`<br/>`agromind/search/algorithms.py`<br/>`agromind/search/planner.py`<br/>`data/agro_network.json` | Walks through **`BFS`, `UCS`, `Greedy`, and `A*`** line by line, proves why the Haversine straight-line distance $h(n)$ is **admissible** ($h(n) \le h^*(n)$), and demonstrates the **State-Space `A*` Crop Recovery Planner**. |
| **Member 3** | **Knowledge Base & Expert System Lead** <br/>`feat/expert-system` | `agromind/expert/engine.py`<br/>`data/disease_rules.json` | Explains **Forward Chaining**, working memory vs. production rules, how Certainty Factors (CF) distinguish `FIRED_EXACT` vs `PARTIAL_MATCH`, and how the **reasoning trace** makes diagnosis white-box. |
| **Member 4** | **Interpretable ML, Dashboard UI & QA Lead** <br/>`feat/ml-and-dashboard` | `agromind/ml/recommender.py`<br/>`data/crop_soil_dataset.csv`<br/>`agromind/web/static/*`<br/>`tests/test_agromind.py` | Explains the 300-row Cameroon agro-climate dataset, **5-fold Cross-Validation** comparing **Decision Tree vs. KNN**, how `decision_path()` extracts human-readable `IF-THEN` rules, and runs the live offline demo. |

---

## 2. Likely Examiner Questions & Crisp Answers

1. **Q: How do you prove it works completely without internet connectivity?**  
   *A:* Turn on Airplane Mode during the live demo! All datasets (`data/*.json`, `data/*.csv`), the SQLite database, scikit-learn models, and HTML/CSS/JS assets have **zero external URLs or cloud APIs** and bind strictly to `127.0.0.1:8000`.
2. **Q: Why is `A*` better than `BFS` and `UCS` on your agricultural route graph?**  
   *A:* `BFS` ignores km distance and rainy-season mud penalties (can return suboptimal routes); `UCS` guarantees optimal cost but expands nodes blindly in all directions; **`A*`** uses $f(n) = g(n) + h(n)$ with the admissible Haversine straight-line distance $h(n)$, guaranteeing the exact same optimal cost as `UCS` while expanding fewer nodes.
3. **Q: Why did you choose a Decision Tree + Forward-Chaining Rule Engine instead of a deep neural network?**  
   *A:* The exam asks for **AI that we can understand**. Both our Forward-Chaining Expert System and Decision Tree are **white-box models**: every single output comes with an explicit fired rule chain or exact `IF feature <= threshold` split path that both farmers and examiners can audit.
