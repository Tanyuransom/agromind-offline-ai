(function () {
  "use strict";

  function esc(s) {
    return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
      if (btn.dataset.tab === "t-history") loadHistory();
    });
  });

  async function postJson(url, body) {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return r.json();
  }

  async function runRoute() {
    const start = document.getElementById("route-start").value;
    const goal = document.getElementById("route-goal").value;
    const season = document.getElementById("route-season").value;
    const res = await postJson("/api/v1/search/route", { start, goal, season });
    document.getElementById("route-summary").innerHTML =
      `<strong>${esc(res.start)} &rarr; ${esc(res.goal)} (${esc(res.season)} season)</strong> &middot; Straight-line Haversine heuristic <code>h(start) = ${res.straight_line_h_km} km</code> &middot; Optimal effective cost: <strong>${res.optimal_effective_cost} km-eq</strong>`;
    document.getElementById("route-tbody").innerHTML = (res.comparisons || [])
      .map(
        (c) => `<tr>
          <td><strong>${esc(c.algorithm)}</strong></td>
          <td>${c.is_optimal_cost ? "✓ Optimal" : "Suboptimal"}</td>
          <td><strong>${c.effective_cost}</strong></td>
          <td>${c.raw_distance_km} km</td>
          <td>${c.hops}</td>
          <td><strong>${c.nodes_expanded}</strong></td>
          <td><code>${esc(c.path.join(" → "))}</code></td>
        </tr>`
      )
      .join("");
  }

  async function runPlan() {
    const res = await postJson("/api/v1/search/plan", {
      has_pests: document.getElementById("p-pests").checked,
      has_fungus: document.getElementById("p-fungus").checked,
      is_dry: document.getElementById("p-dry").checked,
      low_nutrients: document.getElementById("p-nutr").checked,
      has_weeds: document.getElementById("p-weeds").checked,
      budget_fcfa: Number(document.getElementById("p-budget").value),
      organic_only: document.getElementById("p-organic").checked,
    });
    const cls = res.feasible_within_budget ? "banner" : "banner warn";
    const rows = (res.steps || [])
      .map(
        (s) => `<tr><td>${s.step}</td><td><strong>${esc(s.action)}</strong></td><td>${s.cost_fcfa.toLocaleString()} FCFA</td><td>${s.organic ? "Organic" : "Conventional"}</td><td>${esc(s.description)}</td></tr>`
      )
      .join("");
    document.getElementById("plan-output").innerHTML = `
      <div class="${cls}">
        <strong>${res.feasible_within_budget ? "✓ Within Budget" : "⚠ Exceeds Budget"}:</strong>
        Total Cost <strong>${res.total_cost_fcfa.toLocaleString()} FCFA</strong> (Budget: ${res.budget_fcfa.toLocaleString()} FCFA, States Expanded by A*: ${res.nodes_expanded})
      </div>
      <div class="table-wrap mt-12">
        <table class="data-table">
          <thead><tr><th>Step</th><th>Action</th><th>Cost</th><th>Type</th><th>Agronomic Explanation</th></tr></thead>
          <tbody>${rows || "<tr><td colspan='5'>Field is already healthy — no actions needed!</td></tr>"}</tbody>
        </table>
      </div>`;
  }

  async function runExpert() {
    const crop = document.getElementById("exp-crop").value;
    const symptoms = Array.from(document.querySelectorAll(".sym-cb:checked")).map((cb) => cb.value);
    const res = await postJson("/api/v1/diagnose", { crop, symptoms });
    const top = res.top_diagnosis;
    let html = "";
    if (!top) {
      html = `<div class="banner warn">No diagnostic rule fired (select at least 1 matching symptom).</div>`;
    } else {
      html = `<div class="banner">
        <strong>Top Diagnosis (${esc(top.rule_id)} · ${esc(top.match_status)} · CF = ${(top.certainty_factor * 100).toFixed(0)}%):</strong>
        ${esc(top.diagnosis)} [Severity: ${esc(top.severity)}] &middot; Est. Cost: ${top.estimated_cost_fcfa.toLocaleString()} FCFA<br/>
        <strong>Organic Remedy:</strong> ${esc(top.organic_remedy)}<br/>
        <strong>Chemical Remedy:</strong> ${esc(top.chemical_remedy)}<br/>
        <strong>Prevention:</strong> ${esc(top.prevention)}
      </div>`;
    }
    html += `<div class="trace-box">${esc((res.reasoning_trace || []).join("\n"))}</div>`;
    document.getElementById("expert-output").innerHTML = html;
  }

  async function runML() {
    const res = await postJson("/api/v1/recommend", {
      N: Number(document.getElementById("ml-n").value),
      P: Number(document.getElementById("ml-p").value),
      K: Number(document.getElementById("ml-k").value),
      ph: Number(document.getElementById("ml-ph").value),
      temperature_c: Number(document.getElementById("ml-temp").value),
      rainfall_mm: Number(document.getElementById("ml-rain").value),
      humidity_pct: Number(document.getElementById("ml-hum").value),
    });
    const bm = res.model_benchmarks;
    document.getElementById("ml-output").innerHTML = `
      <div class="banner">
        <strong>Recommended Crop (Decision Tree): ${esc(res.recommended_crop)}</strong> (${esc(res.agro_ecological_zone)})<br/>
        <strong>KNN Cross-Check:</strong> ${esc(res.knn_cross_check_crop)} (${res.models_agree ? "✓ Models Agree" : "Alternative Candidate"}) &middot;
        5-Fold CV Accuracy: Decision Tree <strong>${bm.decision_tree_5fold_cv}%</strong> vs KNN <strong>${bm.knn_5fold_cv}%</strong>
      </div>
      <div class="trace-box">EXACT DECISION TREE RULE PATH (WHITE-BOX EXPLANATION):\n${esc((res.decision_tree_rule_path || []).map((s, i) => `  Step ${i + 1}: IF ${s}`).join("\n"))}\n  ==> RECOMMEND: ${esc(res.recommended_crop)}</div>`;
  }

  async function loadHistory() {
    const r = await fetch("/api/v1/history");
    const data = await r.json();
    document.getElementById("hist-tbody").innerHTML = (data.history || [])
      .map((h) => `<tr><td>${h.id}</td><td>${esc(h.created_at)}</td><td><code>${esc(h.endpoint)}</code></td><td>${esc(h.summary)}</td></tr>`)
      .join("");
  }

  async function init() {
    const boot = await (await fetch("/api/v1/bootstrap")).json();
    document.getElementById("pill-hubs").textContent = `${boot.network.node_count} Cameroon Hubs`;
    document.getElementById("pill-rules").textContent = `${boot.expert_catalog.rule_count} Expert Rules`;
    document.getElementById("pill-ml").textContent = `DT ${boot.ml_benchmarks.dt_5fold_cv_pct}% · KNN ${boot.ml_benchmarks.knn_5fold_cv_pct}% CV`;

    const hubs = boot.network.nodes.map((n) => `<option value="${esc(n.name)}">${esc(n.name)} (${esc(n.region)})</option>`).join("");
    document.getElementById("route-start").innerHTML = hubs;
    document.getElementById("route-goal").innerHTML = hubs;
    document.getElementById("route-start").value = "Nkambe";
    document.getElementById("route-goal").value = "Douala";

    document.getElementById("exp-crop").innerHTML = boot.expert_catalog.crops
      .map((c) => `<option value="${esc(c)}">${esc(c.toUpperCase())}</option>`)
      .join("");
    document.getElementById("symptom-checkboxes").innerHTML = boot.expert_catalog.symptoms
      .map((s) => `<label><input type="checkbox" class="sym-cb" value="${esc(s)}" /> ${esc(s.replaceAll("_", " "))}</label>`)
      .join("");

    document.getElementById("btn-run-route").addEventListener("click", runRoute);
    document.getElementById("btn-run-plan").addEventListener("click", runPlan);
    document.getElementById("btn-run-expert").addEventListener("click", runExpert);
    document.getElementById("btn-run-ml").addEventListener("click", runML);
    document.getElementById("btn-refresh-hist").addEventListener("click", loadHistory);

    document.getElementById("btn-sample-faw").addEventListener("click", () => {
      document.getElementById("exp-crop").value = "maize";
      document.querySelectorAll(".sym-cb").forEach((cb) => {
        cb.checked = ["ragged_leaf_holes", "sawdust_frass_in_whorl", "caterpillars_visible"].includes(cb.value);
      });
      runExpert();
    });
    document.getElementById("btn-sample-cocoa").addEventListener("click", () => {
      document.getElementById("exp-crop").value = "cocoa";
      document.querySelectorAll(".sym-cb").forEach((cb) => {
        cb.checked = ["dark_brown_pod_lesions", "white_fungal_bloom_on_pods", "heavy_shade_high_humidity"].includes(cb.value);
      });
      runExpert();
    });
    document.getElementById("btn-preset-cocoa").addEventListener("click", () => {
      document.getElementById("ml-n").value = 60;
      document.getElementById("ml-p").value = 35;
      document.getElementById("ml-k").value = 60;
      document.getElementById("ml-ph").value = 5.8;
      document.getElementById("ml-temp").value = 26.0;
      document.getElementById("ml-rain").value = 2100;
      document.getElementById("ml-hum").value = 85;
      runML();
    });
    document.getElementById("btn-preset-sahel").addEventListener("click", () => {
      document.getElementById("ml-n").value = 40;
      document.getElementById("ml-p").value = 28;
      document.getElementById("ml-k").value = 30;
      document.getElementById("ml-ph").value = 6.7;
      document.getElementById("ml-temp").value = 32.5;
      document.getElementById("ml-rain").value = 550;
      document.getElementById("ml-hum").value = 40;
      runML();
    });

    await runRoute();
    await runPlan();
    document.getElementById("btn-sample-faw").click();
    await runML();
  }

  init();
})();
