if (window.__TANIT_SENSE_APP_INITIALIZED__) {
  // Already initialized
} else {
  window.__TANIT_SENSE_APP_INITIALIZED__ = true;
  (() => {
    "use strict";

  const stores = window.TANIT_POC_STORES || [];
  const source = window.TANIT_POC_SOURCE || {};
  const uxScenarios = window.TANIT_UX_SCENARIOS || [];
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

  const state = {
    manager: "Sarah Ben Salem",
    storeId: stores.find((store) => store.id === 61)?.id || stores[0]?.id,
    horizon: 14,
    round: 0,
    page: "overview",
    narrativeIndex: 0,
    alertFilter: "all",
    storePreferences: {},
    feedbackRecords: [],
    onboardingStep: 1,
    demoSession: null,
    backendWorkflowResult: null,
    authMode: "browser-only",
    scenarioId: "normal-hybrid-ready",
    model: null,
  };
  let modalReturnFocus = null;

  const genericProducts = [
    ["SIM-1001", "Essential knit", "Navy", 4, 59.9, 31.2],
    ["SIM-1002", "Everyday denim", "Stone", 6, 75.9, 35.4],
    ["SIM-1003", "Lightweight jacket", "Black", 3, 89.9, 48.8],
    ["SIM-1004", "Cotton top", "Ivory", 5, 39.9, 18.6],
  ];

  const cartReasonOptions = [
    ["", "Select a reason when required"],
    ["LOCAL_STORE_KNOWLEDGE", "Local store knowledge"],
    ["CASH_FLOW_TIGHT", "Cash-flow protection"],
    ["OVERSTOCK_RISK", "Overstock risk"],
    ["MANUAL_RESTOCK_ALREADY_PLACED", "Manual replenishment already planned"],
    ["SUPPLIER_OR_DELIVERY_CONSTRAINT", "Supplier or delivery constraint"],
    ["OTHER", "Other manager reason"],
  ];

  const navLabels = {
    overview: "Overview",
    agent: "Store agent",
    forecast: "Forecast studio",
    cart: "AI cart",
    alerts: "Alerts",
    evidence: "Data & evidence",
    feedback: "POC feedback",
  };

  // Seeded deterministic PRNG
  function mulberry32(seed) {
    return function random() {
      let t = (seed += 0x6d2b79f5);
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function currentStore() {
    return stores.find((store) => store.id === Number(state.storeId)) || stores[0];
  }

  function currentScenario() {
    return uxScenarios.find((scenario) => scenario.id === state.scenarioId) || uxScenarios[0];
  }

  function defaultPreferenceForStore(store) {
    const variants = [
      { risk: "conservative", objective: "cash", delivery: "weekly", alerts: "critical" },
      { risk: "balanced", objective: "balanced", delivery: "twice-weekly", alerts: "daily" },
      { risk: "growth", objective: "availability", delivery: "flexible", alerts: "all" },
    ];
    return {
      ...variants[store.id % variants.length],
      localNote: store.actuals.units
        ? "Review local events and visual-merchandising changes before final approval."
        : "New-store context: use wider uncertainty and request manager confirmation.",
      savedAt: null,
    };
  }

  function currentPreference() {
    const store = currentStore();
    if (!state.storePreferences[store.id]) {
      state.storePreferences[store.id] = defaultPreferenceForStore(store);
    }
    return state.storePreferences[store.id];
  }

  function formatNumber(value, maximumFractionDigits = 0) {
    return new Intl.NumberFormat("en-US", { maximumFractionDigits }).format(value);
  }

  function formatCurrency(value) {
    return `${formatNumber(value, 2)} TND`;
  }

  function shortDate(isoDate) {
    if (!isoDate) return "—";
    return new Intl.DateTimeFormat("en", { month: "short", day: "numeric" }).format(
      new Date(`${isoDate}T12:00:00`),
    );
  }

  function safeName(value) {
    return String(value || "Store manager").trim().slice(0, 50) || "Store manager";
  }

  function setDemoAuthStatus(message, stateName = "fallback") {
    const status = $("#demoAuthStatus");
    if (!status) return;
    status.textContent = message;
    status.dataset.state = stateName;
  }

  async function requestDemoSession(manager, store) {
    try {
      const response = await fetch("/api/v1/demo/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          manager_name: safeName(manager),
          store_reference: `poc-store:${store.id}:${store.name}`,
        }),
      });
      if (!response.ok) throw new Error(`Demo session unavailable (${response.status})`);
      const session = await response.json();
      if (!session.simulated_only || !session.access_token) {
        throw new Error("Invalid demo session response");
      }
      state.demoSession = session;
      state.authMode = "simulated-api";
      setDemoAuthStatus(
        "Simulated authenticated session active. The token is short-lived and kept only in page memory.",
        "active",
      );
      return session;
    } catch (_error) {
      state.demoSession = null;
      state.authMode = "browser-only";
      setDemoAuthStatus(
        "Browser-only fallback active. No profile was sent to a backend or identity provider.",
        "fallback",
      );
      return null;
    }
  }

  function profilePayloadForStore(store) {
    const preference = state.storePreferences[store.id] || defaultPreferenceForStore(store);
    const countryCode = store.country === "Algeria" ? "DZ" : "TN";
    return {
      name: store.name,
      country_code: countryCode,
      region: store.region,
      catchment_area: safeProfileText(
        store.profile?.catchmentNote,
        "Local area context not provided",
        200,
      ),
      store_format: store.profile?.format || "not-confirmed",
      primary_category: store.profile?.primaryCategory || null,
      manager_preferences: {
        risk_posture: preference.risk,
        primary_objective: preference.objective,
        delivery_cadence: preference.delivery,
        alert_preference: preference.alerts,
        local_context: preference.localNote,
      },
      operational_constraints: {
        monthly_budget_cap_tnd: null,
        storage_capacity_units: null,
        accepted_delivery_days: [],
        logistics_mode: store.profile?.fulfillment || "not-confirmed",
      },
    };
  }

  async function persistDemoProfile(store) {
    if (!state.demoSession?.access_token) return false;
    try {
      const response = await fetch("/api/v1/store/profile", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${state.demoSession.access_token}`,
        },
        body: JSON.stringify(profilePayloadForStore(store)),
      });
      if (!response.ok) throw new Error(`Profile simulation failed (${response.status})`);
      const result = await response.json();
      store.profilePersistence = "simulated-api";
      setDemoAuthStatus(
        `${store.name} profile saved through the simulated authenticated API (${result.created ? "created" : "updated"}).`,
        "active",
      );
      return true;
    } catch (_error) {
      store.profilePersistence = "browser-only";
      setDemoAuthStatus(
        "The simulated API profile save was unavailable. The store remains browser-only.",
        "fallback",
      );
      return false;
    }
  }

  function setBackendWorkflowStatus(message, stateName = "ready") {
    const status = $("#backendWorkflowStatus");
    if (!status) return;
    status.textContent = message;
    status.dataset.state = stateName;
  }

  function appendBackendListItem(list, text) {
    const item = document.createElement("li");
    item.textContent = text;
    list.appendChild(item);
  }

  function backendApiReady() {
    return Boolean(
      state.demoSession?.access_token
      && currentStore()?.profilePersistence === "simulated-api",
    );
  }

  function resetBackendWorkflow() {
    state.backendWorkflowResult = null;
    $("#backendWorkflowResult").hidden = true;
    $("#refreshBackendResult").disabled = true;
    $("#runBackendWorkflow").disabled = !backendApiReady();
    setBackendWorkflowStatus(
      backendApiReady()
        ? "Ready to run the authenticated deterministic POC for this store."
        : "Browser-only fallback: the backend workflow is unavailable.",
      backendApiReady() ? "ready" : "fallback",
    );
  }

  function renderBackendWorkflowResult(result) {
    state.backendWorkflowResult = result;
    const container = $("#backendWorkflowResult");
    const forecast = result.forecast;
    const xai = result.xai;
    container.hidden = false;
    $("#refreshBackendResult").disabled = false;
    $("#backendWorkflowId").textContent = `Immutable workflow result · ${result.workflow_run_id}`;

    if (result.state !== "COMPLETED" || !forecast || !xai) {
      $("#backendForecastState").textContent = "BLOCKED";
      $("#backendForecastState").className = "status blocked";
      $("#backendP50").textContent = "Not produced";
      $("#backendP90").textContent = "Not produced";
      $("#backendConfidence").textContent = "Not available";
      $("#backendXaiSource").textContent = "The deterministic evidence gate blocked this result.";
      $("#backendForecastMeta").textContent = "No quantity was invented as a fallback.";
      const limitations = $("#backendLimitations");
      limitations.replaceChildren();
      (result.limitations || ["Required evidence is unavailable."]).forEach((item) => appendBackendListItem(limitations, item));
      $("#backendMarketEvidence").replaceChildren();
      setBackendWorkflowStatus("Analysis completed in a blocked state. Review the evidence limitations.", "blocked");
      return;
    }

    $("#backendForecastState").textContent = forecast.state.replaceAll("_", " ");
    $("#backendForecastState").className = `status ${forecast.state === "COLD_START" ? "pending" : "active"}`;
    $("#backendP50").textContent = `${formatNumber(forecast.final_p50_units, 1)} units`;
    $("#backendP90").textContent = `${formatNumber(forecast.final_p90_units, 1)} units`;
    $("#backendConfidence").textContent = `${formatNumber(forecast.confidence_score * 100, 0)}%`;
    $("#backendXaiSource").textContent = xai.source_summary;
    $("#backendForecastMeta").textContent = `${forecast.horizon_days}-day horizon · ${forecast.platform_model_version || "platform model version unavailable"} · BI baseline unavailable`;

    const limitations = $("#backendLimitations");
    limitations.replaceChildren();
    const limitationItems = result.limitations?.length ? result.limitations : ["No additional limitation was supplied."];
    limitationItems.forEach((item) => appendBackendListItem(limitations, item));

    const marketGrid = $("#backendMarketEvidence");
    marketGrid.replaceChildren();
    if (!xai.market_evidence?.length) {
      const empty = document.createElement("p");
      empty.className = "backend-result-meta";
      empty.textContent = "No external market evidence was available.";
      marketGrid.appendChild(empty);
    } else {
      xai.market_evidence.forEach((evidence) => {
        const card = document.createElement("article");
        card.className = "backend-market-card";
        const title = document.createElement("strong");
        title.textContent = (evidence.feature_family || "market signal").replaceAll("_", " ");
        const freshness = document.createElement("span");
        freshness.textContent = `${evidence.freshness_state} · ${formatNumber(evidence.confidence_score * 100, 0)}% source confidence`;
        const decay = document.createElement("span");
        decay.textContent = `Decay ${formatNumber(evidence.decay_factor * 100, 0)}% · ${evidence.source_version}`;
        const provenance = document.createElement("small");
        provenance.textContent = evidence.provenance_ref;
        card.append(title, freshness, decay, provenance);
        marketGrid.appendChild(card);
      });
    }
    setBackendWorkflowStatus("Authenticated backend analysis completed and saved immutably for this local session.", "active");
  }

  async function backendWorkflowRequest(url, options = {}) {
    if (!backendApiReady()) {
      throw new Error("The local authenticated API is unavailable. Continue with the browser-only simulation.");
    }
    const response = await fetch(url, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        "Authorization": `Bearer ${state.demoSession.access_token}`,
        ...(options.headers || {}),
      },
    });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      const retry = response.headers.get("Retry-After");
      const detail = body.detail || `Backend workflow unavailable (${response.status})`;
      throw new Error(retry ? `${detail}. Try again in ${retry} seconds.` : detail);
    }
    return response.json();
  }

  async function executeBackendWorkflow() {
    const button = $("#runBackendWorkflow");
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    setBackendWorkflowStatus("Running the deterministic forecast and XAI slice…", "loading");
    try {
      const result = await backendWorkflowRequest("/api/v1/workflow-executions", {
        method: "POST",
        body: JSON.stringify({
          request_type: "FORECAST",
          target_type: "SKU",
          target_id: "POC-SKU-001",
          horizon_days: 14,
        }),
      });
      renderBackendWorkflowResult(result);
    } catch (error) {
      setBackendWorkflowStatus(error.message, "error");
    } finally {
      button.disabled = !backendApiReady();
      button.removeAttribute("aria-busy");
    }
  }

  async function refreshBackendWorkflowResult() {
    const workflowRunId = state.backendWorkflowResult?.workflow_run_id;
    if (!workflowRunId) return;
    const button = $("#refreshBackendResult");
    button.disabled = true;
    setBackendWorkflowStatus("Refreshing the immutable saved result…", "loading");
    try {
      const result = await backendWorkflowRequest(`/api/v1/workflow-results/${encodeURIComponent(workflowRunId)}`);
      renderBackendWorkflowResult(result);
    } catch (error) {
      setBackendWorkflowStatus(error.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  function safeProfileText(value, fallback, maximumLength = 60) {
    const cleaned = String(value || "")
      .replace(/[<>&"']/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, maximumLength);
    return cleaned || fallback;
  }

  // Smooth Catmull-Rom to Cubic Bezier spline converter
  function getSplinePath(points) {
    if (!points || !points.length) return "";
    if (points.length === 1) return `M ${points[0].x.toFixed(1)},${points[0].y.toFixed(1)}`;
    if (points.length === 2) {
      return `M ${points[0].x.toFixed(1)},${points[0].y.toFixed(1)} L ${points[1].x.toFixed(1)},${points[1].y.toFixed(1)}`;
    }

    let path = `M ${points[0].x.toFixed(1)},${points[0].y.toFixed(1)}`;
    for (let i = 0; i < points.length - 1; i++) {
      const p0 = i > 0 ? points[i - 1] : points[i];
      const p1 = points[i];
      const p2 = points[i + 1];
      const p3 = i < points.length - 2 ? points[i + 2] : p2;

      const cp1x = p1.x + (p2.x - p0.x) / 6;
      const cp1y = p1.y + (p2.y - p0.y) / 6;
      const cp2x = p2.x - (p3.x - p1.x) / 6;
      const cp2y = p2.y - (p3.y - p1.y) / 6;

      path += ` C ${cp1x.toFixed(1)},${cp1y.toFixed(1)} ${cp2x.toFixed(1)},${cp2y.toFixed(1)} ${p2.x.toFixed(1)},${p2.y.toFixed(1)}`;
    }
    return path;
  }

  // =========================================================================
  // ANIMATED CUSTOM DROPDOWN ENGINE (NOT STATIC HTML)
  // =========================================================================

  const customDropdownInstances = new Map();

  function buildCustomDropdown(selectElem, containerElem) {
    if (!selectElem) return;
    const container = containerElem || selectElem.parentElement;
    if (!container) return;

    // Remove any previously built custom dropdown
    const existing = container.querySelector ? container.querySelector(".custom-dropdown-wrap") : null;
    if (existing) existing.remove();

    const wrap = document.createElement("div");
    wrap.className = "custom-dropdown-wrap";

    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "custom-dropdown-trigger";
    trigger.setAttribute("aria-haspopup", "listbox");
    trigger.setAttribute("aria-expanded", "false");

    const valSpan = document.createElement("span");
    valSpan.className = "custom-dropdown-val";

    const arrowSpan = document.createElement("span");
    arrowSpan.className = "custom-dropdown-arrow";
    arrowSpan.innerHTML = `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>`;

    trigger.appendChild(valSpan);
    trigger.appendChild(arrowSpan);

    const menu = document.createElement("div");
    menu.className = "custom-dropdown-menu";
    menu.setAttribute("role", "listbox");

    let highlightedIndex = -1;

    function renderOptions() {
      menu.innerHTML = "";
      const currentVal = selectElem.value;
      const options = Array.from(selectElem.options);

      options.forEach((opt, idx) => {
        const item = document.createElement("div");
        item.className = `custom-dropdown-option ${opt.value === currentVal ? "selected" : ""}`;
        item.setAttribute("role", "option");
        item.setAttribute("aria-selected", opt.value === currentVal ? "true" : "false");
        item.setAttribute("data-val", opt.value);
        item.setAttribute("tabindex", "-1");

        const store = stores.find((s) => String(s.id) === opt.value);
        if (store) {
          item.innerHTML = `
            <div>
              <div class="opt-name">${store.name}</div>
              <div class="opt-meta">${store.region} · ${store.country} ${store.actuals.units ? `(${formatNumber(store.actuals.units)} units)` : "(Cold start)"}</div>
            </div>
            <span class="opt-check">✓</span>
          `;
        } else {
          item.innerHTML = `<span>${opt.textContent}</span><span class="opt-check">✓</span>`;
        }

        item.addEventListener("click", () => {
          selectElem.value = opt.value;
          selectElem.dispatchEvent(new Event("change", { bubbles: true }));
          selectElem.dispatchEvent(new Event("input", { bubbles: true }));
          closeAllDropdowns();
          updateTriggerLabel();
        });

        menu.appendChild(item);
      });
    }

    function updateTriggerLabel() {
      trigger.disabled = Boolean(selectElem.disabled);
      trigger.classList.toggle("disabled", Boolean(selectElem.disabled));
      const selectedOpt = selectElem.options[selectElem.selectedIndex];
      if (selectedOpt) {
        const store = stores.find((s) => String(s.id) === selectedOpt.value);
        if (store) {
          valSpan.textContent = `${store.name} (${store.region})`;
        } else {
          valSpan.textContent = selectedOpt.textContent;
        }
      } else {
        valSpan.textContent = "Select...";
      }
      renderOptions();
    }

    trigger.addEventListener("click", (e) => {
      if (selectElem.disabled) return;
      e.stopPropagation();
      const isOpen = wrap.classList.contains("open");
      closeAllDropdowns();
      if (!isOpen) {
        wrap.classList.add("open");
        trigger.setAttribute("aria-expanded", "true");
        const sel = menu.querySelector(".selected");
        if (sel) sel.scrollIntoView({ block: "nearest" });
      }
    });

    trigger.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown" || e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        if (!wrap.classList.contains("open")) {
          wrap.classList.add("open");
          trigger.setAttribute("aria-expanded", "true");
        }
        const items = $$(".custom-dropdown-option", menu);
        if (items.length) {
          highlightedIndex = Math.max(0, items.findIndex((it) => it.classList.contains("selected")));
          items[highlightedIndex]?.focus();
        }
      }
    });

    menu.addEventListener("keydown", (e) => {
      const items = $$(".custom-dropdown-option", menu);
      if (!items.length) return;
      if (e.key === "ArrowDown") {
        e.preventDefault();
        highlightedIndex = (highlightedIndex + 1) % items.length;
        items[highlightedIndex]?.focus();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        highlightedIndex = (highlightedIndex - 1 + items.length) % items.length;
        items[highlightedIndex]?.focus();
      } else if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        if (highlightedIndex >= 0 && items[highlightedIndex]) {
          items[highlightedIndex].click();
          trigger.focus();
        }
      } else if (e.key === "Escape") {
        e.preventDefault();
        closeAllDropdowns();
        trigger.focus();
      }
    });

    wrap.appendChild(trigger);
    wrap.appendChild(menu);
    container.appendChild(wrap);

    updateTriggerLabel();

    // Register instance
    if (selectElem.id) {
      customDropdownInstances.set(selectElem.id, {
        wrap,
        update: updateTriggerLabel,
      });
    }
    return { wrap, update: updateTriggerLabel };
  }

  function initializeAllDropdowns() {
    const dropdownConfigs = [
      ["storeSelect", "loginStoreSelectContainer"],
      ["activeStoreSelect", "topbarStoreSelectContainer"],
      ["uxScenarioSelect", "scenarioSelectContainer"],
      ["cartDecisionReason", "cartDecisionReasonContainer"],
      ["riskPreference", "riskPreferenceContainer"],
      ["primaryObjective", "primaryObjectiveContainer"],
      ["deliveryCadence", "deliveryCadenceContainer"],
      ["alertPreference", "alertPreferenceContainer"],
      ["feedbackStateClear", "feedbackStateClearContainer"],
      ["feedbackSourceClear", "feedbackSourceClearContainer"],
      ["feedbackActionClear", "feedbackActionClearContainer"],
      ["feedbackHelpfulness", "feedbackHelpfulnessContainer"],
      ["feedbackEase", "feedbackEaseContainer"],
      ["newStoreCountry", "newStoreCountryContainer"],
      ["newStoreFormat", "newStoreFormatContainer"],
      ["newPrimaryCategory", "newPrimaryCategoryContainer"],
      ["newFulfillment", "newFulfillmentContainer"],
      ["newDeliveryCadence", "newDeliveryCadenceContainer"],
      ["newRiskPreference", "newRiskPreferenceContainer"],
      ["newPrimaryObjective", "newPrimaryObjectiveContainer"],
      ["newAlertPreference", "newAlertPreferenceContainer"],
    ];

    dropdownConfigs.forEach(([selId, containerId]) => {
      const select = $(`#${selId}`);
      const container = $(`#${containerId}`);
      if (select && container) {
        buildCustomDropdown(select, container);
      }
    });
  }

  function closeAllDropdowns() {
    $$(".custom-dropdown-wrap.open").forEach((el) => {
      el.classList.remove("open");
      const trig = el.querySelector(".custom-dropdown-trigger");
      if (trig) trig.setAttribute("aria-expanded", "false");
    });
  }

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".custom-dropdown-wrap")) {
      closeAllDropdowns();
    }
  });

  // =========================================================================
  // SIMULATION MODEL & HYBRID FORECASTING
  // =========================================================================

  function simulateStore(store, horizon = state.horizon) {
    const random = mulberry32(store.id * 1009 + state.round * 313 + horizon * 17);
    const preference = currentPreference();
    const hasActivity = store.actuals.units > 0;
    const observedDays = Math.max(1, store.actuals.daily.length);
    const observedDaily = hasActivity ? store.actuals.units / observedDays : 0;
    const cohortDaily = 19 + (store.id % 7) * 2.4;
    const dailyBase = hasActivity ? observedDaily * (0.46 + random() * 0.12) : cohortDaily;
    const baseline = Math.round(dailyBase * horizon);

    const driverTemplates = [
      ["Seasonal profile", 0.07 + random() * 0.05, "Season and collection timing", "seasonality", "sim-season-v1", "Active · 7-day window", "Linear to expiry"],
      ["Web interest", 0.035 + random() * 0.07, "Simulated search and browsing trend", "web_trends", "sim-web-v1", "Active · 48-hour window", "Linear 48h"],
      ["Local weather", -0.045 + random() * 0.08, "Simulated local forecast", "weather", "sim-weather-v1", "Active · 24-hour window", "Exponential half-life 12h"],
      ["Store context", hasActivity ? 0.025 + random() * 0.035 : 0.06 + random() * 0.04, "Store format and catchment assumptions", "store_context", "sim-profile-v1", "Active until profile change", "No decay"],
    ];
    const drivers = driverTemplates.map(([name, ratio, evidence, featureFamily, sourceVersion, validity, decay]) => ({
      name,
      value: Math.round(baseline * ratio),
      evidence,
      featureFamily,
      sourceVersion,
      validity,
      decay,
      provenance: `sim:${featureFamily}:${store.id}`,
    }));
    if (random() > 0.58) drivers[2].value *= -1;
    const adjustment = drivers.reduce((sum, driver) => sum + driver.value, 0);
    const finalDemand = Math.max(8, baseline + adjustment);
    const confidence = hasActivity
      ? Math.round(72 + Math.min(14, observedDays * 1.4) + random() * 4)
      : Math.round(46 + random() * 8);
    const uncertainty = hasActivity ? 0.17 + random() * 0.06 : 0.38 + random() * 0.08;
    const lower = Math.max(0, Math.round(finalDemand * (1 - uncertainty)));
    const upper = Math.round(finalDemand * (1 + uncertainty));

    const rawForecast = Array.from({ length: horizon }, (_, index) => {
      const cycle = 1 + Math.sin((index / 7) * Math.PI * 2 - 0.8) * 0.18;
      const noise = 0.88 + random() * 0.24;
      return dailyBase * cycle * noise;
    });
    const rawTotal = rawForecast.reduce((sum, value) => sum + value, 0) || 1;
    const forecast = rawForecast.map((value, index) => ({
      label: `D${index + 1}`,
      value: Math.max(1, Math.round((value / rawTotal) * finalDemand)),
    }));

    const productSource = store.actuals.topProducts.length ? store.actuals.topProducts : genericProducts;
    const cart = productSource.slice(0, 4).map((product, index) => {
      const [sku, name, color, historicUnits, retailPrice, cost] = product;
      const pack = index % 2 === 0 ? 6 : 4;
      const stock = Math.max(0, Math.round(random() * 9));
      const demandShare = Math.max(pack, Math.round(finalDemand * (0.08 + index * 0.018)));
      const rawNeed = Math.max(pack, demandShare - stock + Math.round(historicUnits / 2));
      const objectiveOffset = preference.objective === "availability"
        ? pack
        : preference.objective === "cash"
          ? -pack
          : 0;
      const quantity = Math.max(pack, Math.ceil((rawNeed + objectiveOffset) / pack) * pack);
      return {
        id: `${store.id}-${sku}`,
        sku: String(sku),
        name: String(name),
        color: String(color),
        pack,
        moq: pack,
        stock,
        demand: demandShare,
        retailPrice: Number(retailPrice),
        unitCost: Number(cost),
        quantity,
        originalQuantity: quantity,
        decision: "pending",
        decisionReason: "",
        reasonCode: "",
        managerComment: "",
        simulatedAvailability: "Available in simulation",
        simulatedDelivery: "3–5 simulated days",
        auditHistory: ["PROPOSED · deterministic simulation"],
        removed: false,
      };
    });

    const dominantCategory = store.actuals.categories[0]?.[0] || store.profile?.primaryCategory || "WOMEN";
    const alerts = [
      {
        id: "trend",
        level: hasActivity ? "high" : "medium",
        title: `${dominantCategory.replaceAll("_", " ")} interest is moving`,
        text: `Simulated web and seasonal signals add ${Math.max(1, drivers[1].value + drivers[0].value)} units to the ${horizon}-day outlook.`,
        type: "Market signal",
        time: "Now",
        lifecycle: "DELIVERED",
        priority: hasActivity ? 88 : 66,
        occurrenceCount: 3,
        deduplicationKey: `${store.id}:market:${dominantCategory}`,
        recommendedAction: "Review the market evidence and affected cart lines.",
        snoozedUntil: null,
        auditHistory: ["DETECTED", "QUALIFIED", "DELIVERED"],
      },
      {
        id: "stock",
        level: "high",
        title: `${cart.filter((line) => line.stock < line.pack).length} products may need review`,
        text: "Simulated stock assumptions fall below one pack for selected cart lines.",
        type: "Cart action",
        time: "Today",
        lifecycle: "DELIVERED",
        priority: 91,
        occurrenceCount: 2,
        deduplicationKey: `${store.id}:cart:low-stock`,
        recommendedAction: "Review stock assumptions and proposed pack quantities.",
        snoozedUntil: null,
        auditHistory: ["DETECTED", "QUALIFIED", "DELIVERED"],
      },
      {
        id: "confidence",
        level: hasActivity ? "low" : "high",
        title: hasActivity ? "Forecast evidence is within the review range" : "Cold-start uncertainty needs manager input",
        text: hasActivity
          ? `The simulated confidence score is ${confidence}%. Check local context before approving quantities.`
          : "No platform order activity exists for this store in the workbook. The POC uses cohort-style assumptions.",
        type: hasActivity ? "Evidence" : "Cold start",
        time: "This cycle",
        lifecycle: "DELIVERED",
        priority: hasActivity ? 42 : 84,
        occurrenceCount: 1,
        deduplicationKey: `${store.id}:confidence:${hasActivity ? "active" : "cold-start"}`,
        recommendedAction: hasActivity
          ? "Inspect confidence and limitations before reviewing the cart."
          : "Add local manager context before reviewing cold-start quantities.",
        snoozedUntil: null,
        auditHistory: ["DETECTED", "QUALIFIED", "DELIVERED"],
      },
    ];

    const categories = store.actuals.categories.length
      ? store.actuals.categories.map(([name, units]) => ({ name, units, simulated: false }))
      : [["WOMEN",42],["MAN",28],["TEEN_WOMEN",19],["TEEN_MEN",11]].map(([name, units]) => ({ name, units, simulated: true }));

    return applyControlledScenario({
      hasActivity,
      state: hasActivity ? "READY" : "COLD START",
      baseline,
      adjustment,
      finalDemand,
      lower,
      upper,
      confidence,
      forecast,
      drivers,
      cart,
      alerts,
      categories,
      dominantCategory,
      preference,
    });
  }

  function applyControlledScenario(model) {
    const scenario = currentScenario();
    if (!scenario) return model;

    const next = {
      ...model,
      scenario,
      state: scenario.state,
      cartAllowed: scenario.cartAllowed,
      limitations: [],
      sourceLabel: scenario.sourceLabel,
      blockReason: scenario.cartAllowed ? "" : scenario.summary,
    };

    if (scenario.id === "bi-declared-cold-start") {
      next.confidence = Math.min(next.confidence, 67);
      next.lower = Math.max(0, Math.round(next.finalDemand * .58));
      next.upper = Math.round(next.finalDemand * 1.46);
      next.limitations = ["New-store evidence", "Wider uncertainty", "Manager review required"];
    }
    if (scenario.id === "missing-bi-platform-fallback") {
      next.baseline = 0;
      next.adjustment = next.finalDemand;
      next.confidence = 71;
      next.lower = Math.max(0, Math.round(next.finalDemand * .56));
      next.upper = Math.round(next.finalDemand * 1.5);
      next.limitations = ["BI result unavailable", "Platform-only fallback", "Cold-start label"];
    }
    if (scenario.id === "stale-bi-result") {
      next.limitations = ["BI validity window expired", "Refresh required before cart preparation"];
    }
    if (scenario.id === "conflicting-market-evidence") {
      next.limitations = ["BI and market evidence disagree", "Manual evidence review required"];
    }
    if (scenario.id === "no-usable-forecast-evidence") {
      next.baseline = 0;
      next.adjustment = 0;
      next.finalDemand = 0;
      next.lower = 0;
      next.upper = 0;
      next.confidence = 0;
      next.forecast = next.forecast.map((point) => ({ ...point, value: 0 }));
      next.drivers = [{ name: "No usable quantitative evidence", value: 0, evidence: "System abstention" }];
      next.limitations = ["No BI result", "No approved platform forecast", "No quantity generated"];
    }

    if (!scenario.cartAllowed) {
      next.cart = [];
      next.alerts = [{
        id: `scenario-${scenario.id}`,
        level: "high",
        title: `${scenario.state.replaceAll("_", " ")} blocks cart preparation`,
        text: scenario.summary,
        type: "Evidence gate",
        time: "Now",
        lifecycle: "DELIVERED",
        priority: 95,
        occurrenceCount: 1,
        deduplicationKey: `${currentStore().id}:evidence-gate:${scenario.id}`,
        recommendedAction: "Resolve or refresh the evidence state before cart preparation.",
        snoozedUntil: null,
        auditHistory: ["DETECTED", "QUALIFIED", "DELIVERED"],
      }, ...next.alerts];
    }
    return next;
  }

  function populateStoreSelectors() {
    const options = stores.map((store) => `<option value="${store.id}">${store.name} · ${store.country}</option>`).join("");
    const storeSelect = $("#storeSelect");
    const activeStoreSelect = $("#activeStoreSelect");

    if (storeSelect) storeSelect.innerHTML = options;
    if (activeStoreSelect) activeStoreSelect.innerHTML = options;
    if (storeSelect) storeSelect.value = String(state.storeId);
    if (activeStoreSelect) activeStoreSelect.value = String(state.storeId);

    buildCustomDropdown(storeSelect, $("#loginStoreSelectContainer"));
    buildCustomDropdown(activeStoreSelect, $("#topbarStoreSelectContainer"));

    updateStoreGlance();
    populateScenarioSelector();
  }

  function populateScenarioSelector() {
    const select = $("#uxScenarioSelect");
    if (!select) return;
    select.innerHTML = uxScenarios.map((scenario) => (
      `<option value="${scenario.id}">${scenario.label}</option>`
    )).join("");
    select.value = state.scenarioId;
    buildCustomDropdown(select, $("#scenarioSelectContainer"));
  }

  function updateStoreGlance() {
    const store = stores.find((item) => item.id === Number($("#storeSelect").value)) || stores[0];
    const hasActivity = store.actuals.units > 0;
    const glance = $("#storeGlance");
    if (!glance) return;
    glance.innerHTML = `
      <span><b>${store.region} · ${store.country}</b><br>${store.isPrototypeOnboarding ? "New simulated onboarding profile" : hasActivity ? `${formatNumber(store.actuals.units)} workbook activity units` : "No workbook order activity"}</span>
      <span>${hasActivity ? "Activity" : "Cold start"}</span>
    `;
  }

  function setOnboardingStep(step) {
    state.onboardingStep = Math.min(3, Math.max(1, step));
    $$('[data-onboarding-step]').forEach((section) => {
      const active = Number(section.dataset.onboardingStep) === state.onboardingStep;
      section.hidden = !active;
      section.classList.toggle("active", active);
    });
    $$('[data-onboarding-progress]').forEach((item) => {
      const itemStep = Number(item.dataset.onboardingProgress);
      item.classList.toggle("active", itemStep === state.onboardingStep);
      item.classList.toggle("complete", itemStep < state.onboardingStep);
      if (itemStep === state.onboardingStep) item.setAttribute("aria-current", "step");
      else item.removeAttribute("aria-current");
    });
    $("#onboardingBack").hidden = state.onboardingStep === 1;
    $("#onboardingNext").hidden = state.onboardingStep === 3;
    $("#completeOnboarding").hidden = state.onboardingStep !== 3;
    const activeHeading = $(`[data-onboarding-step="${state.onboardingStep}"] h3`);
    if (!$("#onboardingForm").hidden) {
      requestAnimationFrame(() => {
        const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        $("#onboardingForm").scrollIntoView({ block: "start", behavior: reducedMotion ? "auto" : "smooth" });
        activeHeading?.setAttribute("tabindex", "-1");
        activeHeading?.focus({ preventScroll: true });
      });
    }
  }

  function showOnboarding() {
    $("#loginForm").hidden = true;
    $("#onboardingForm").hidden = false;
    $("#loginView").classList.add("onboarding-active");
    $("#newManagerName").value = $("#managerName").value;
    setOnboardingStep(1);
    $("#newManagerName").focus();
  }

  function showExistingStoreLogin() {
    $("#onboardingForm").hidden = true;
    $("#loginForm").hidden = false;
    $("#loginView").classList.remove("onboarding-active");
    setOnboardingStep(1);
  }

  function currentOnboardingStepIsValid() {
    const section = $(`[data-onboarding-step="${state.onboardingStep}"]`);
    const fields = $$("input, select, textarea", section);
    return fields.every((field) => field.reportValidity());
  }

  async function createOnboardedStore() {
    const newId = Math.max(...stores.map((store) => Number(store.id) || 0), 0) + 1;
    const manager = safeName($("#newManagerName").value);
    const store = {
      id: newId,
      name: safeProfileText($("#newStoreName").value, "New retail store"),
      country: $("#newStoreCountry").value,
      region: safeProfileText($("#newStoreRegion").value, "Region not provided"),
      isPrototypeOnboarding: true,
      profile: {
        format: $("#newStoreFormat").value,
        primaryCategory: $("#newPrimaryCategory").value,
        fulfillment: $("#newFulfillment").value,
        catchmentNote: safeProfileText($("#newCatchmentNote").value, "No local-area note provided", 280),
      },
      actuals: { orders: 0, units: 0, procurement: 0, retailValue: 0, daily: [], categories: [], topProducts: [] },
    };

    stores.push(store);
    state.storePreferences[newId] = {
      risk: $("#newRiskPreference").value,
      objective: $("#newPrimaryObjective").value,
      delivery: $("#newDeliveryCadence").value,
      alerts: $("#newAlertPreference").value,
      localNote: safeProfileText(
        $("#newManagerContext").value,
        "Cold-start store: review local context and uncertainty before every decision.",
        280,
      ),
      savedAt: new Date().toISOString(),
    };

    populateStoreSelectors();
    initializeAllDropdowns();
    $("#storeSelect").value = String(newId);
    $("#managerName").value = manager;
    customDropdownInstances.get("storeSelect")?.update();
    await requestDemoSession(manager, store);
    await persistDemoProfile(store);
    $("#onboardingForm").reset();
    showExistingStoreLogin();
    openDashboard(manager, newId);
    showToast(`${store.name} and its simulated store agent are ready.`);
  }

  function openDashboard(manager, storeId) {
    state.manager = safeName(manager);
    state.storeId = Number(storeId);
    state.horizon = 14;
    state.round = 0;
    state.narrativeIndex = 0;
    state.page = "overview";
    $("#loginView").hidden = true;
    $("#appView").hidden = false;
    $("#activeStoreSelect").value = String(state.storeId);

    const activeDropdown = customDropdownInstances.get("activeStoreSelect");
    if (activeDropdown) activeDropdown.update();

    $("#managerDisplay").textContent = state.manager;
    $("#managerInitial").textContent = state.manager.charAt(0).toUpperCase();
    buildModel();
    resetBackendWorkflow();
    navigate("overview");
    try {
      sessionStorage.setItem("tanit_sense_session", JSON.stringify({ manager: state.manager, storeId: state.storeId, page: "overview" }));
    } catch (e) {}
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function buildModel() {
    state.model = simulateStore(currentStore(), state.horizon);
    renderAll();
  }

  function refreshSimulation() {
    state.round += 1;
    state.narrativeIndex = 0;
    buildModel();
    showToast("A new deterministic simulation has been generated.");
  }

  function navigate(page) {
    state.page = page;
    let activeSection = null;
    $$(".page").forEach((section) => {
      const isActive = section.dataset.page === page;
      section.classList.toggle("active", isActive);
      if (isActive) activeSection = section;
    });
    $$("[data-nav]").forEach((button) => {
      const isActive = button.dataset.nav === page && button.classList.contains("nav-item");
      button.classList.toggle("active", isActive);
      if (button.classList.contains("nav-item")) {
        if (isActive) button.setAttribute("aria-current", "page");
        else button.removeAttribute("aria-current");
      }
    });
    $("#breadcrumbSection").textContent = navLabels[page] || "Dashboard";
    setSidebarOpen(false);
    if (page === "forecast") renderForecast();
    if (page === "agent") renderAgentContext();
    if (page === "cart") renderCart();
    if (page === "alerts") renderAlerts();
    if (page === "evidence") renderEvidence();
    if (page === "feedback") renderFeedback();
    try {
      sessionStorage.setItem("tanit_sense_session", JSON.stringify({ manager: state.manager, storeId: state.storeId, page }));
    } catch (e) {}
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: 0, behavior: reducedMotion ? "auto" : "smooth" });
    requestAnimationFrame(() => {
      const heading = activeSection?.querySelector("h1");
      if (heading) {
        heading.setAttribute("tabindex", "-1");
        heading.focus({ preventScroll: true });
      }
    });
  }

  function setSidebarOpen(open) {
    const sidebar = $(".sidebar");
    const menu = $("#mobileMenu");
    const backdrop = $("#sidebarBackdrop");
    sidebar?.classList.toggle("open", open);
    menu?.setAttribute("aria-expanded", String(open));
    menu?.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
    if (backdrop) backdrop.hidden = !open;
    document.body.classList.toggle("navigation-open", open);
  }

  function renderAll() {
    renderScenarioState();
    renderOverview();
    renderAgentContext();
    renderForecast();
    renderCart();
    renderAlerts();
    renderEvidence();
    renderFeedback();
    const store = currentStore();
    $("#dataStateLabel").textContent = state.model.hasActivity ? "Workbook activity" : "Cold-start workspace";
    $("#cartNavCount").textContent = String(activeCartLines().length);
    $("#alertNavCount").textContent = String(state.model.alerts.filter(alertNeedsAction).length);
    $("#feedbackNavCount").textContent = `${state.feedbackRecords.length}/${uxScenarios.length}`;
    $("#activeStoreSelect").value = String(store.id);

    const activeDropdown = customDropdownInstances.get("activeStoreSelect");
    if (activeDropdown) activeDropdown.update();
  }

  function renderScenarioState() {
    const scenario = currentScenario();
    if (!scenario) return;
    $("#uxScenarioSelect").value = scenario.id;
    customDropdownInstances.get("uxScenarioSelect")?.update();
    $("#scenarioSummary").textContent = scenario.summary;
    $("#scenarioStateLabel").textContent = scenario.state;
    $("#scenarioSource").textContent = scenario.sourceLabel;
    $("#scenarioCartPolicy").textContent = scenario.cartAllowed
      ? "Cart proposal available · authenticated manager approval required"
      : "Cart proposal blocked · resolve the evidence state first";
    $("#scenarioState").className = `scenario-state ${scenario.tone}`;
  }

  function activeCartLines() {
    return state.model.cart.filter((line) => !line.removed && line.decision !== "rejected");
  }

  function alertNeedsAction(alert) {
    return ["DELIVERED", "ACKNOWLEDGED"].includes(alert.lifecycle);
  }

  function readablePreference(value) {
    return String(value || "Not set").replaceAll("-", " ").replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
  }

  function renderAgentContext() {
    const store = currentStore();
    const preference = currentPreference();
    const stateLabel = state.model?.state || (store.actuals.units ? "READY" : "COLD START");

    $("#agentStoreName").textContent = `${store.name} Decision Agent`;
    $("#agentStoreMeta").textContent = `Logical instance · Store ${store.id} · ${store.region}, ${store.country}`;
    $("#agentContextFacts").innerHTML = [
      ["Evidence state", stateLabel],
      ["Profile source", store.isPrototypeOnboarding ? "Simulated onboarding" : "Workbook + simulated preferences"],
      ["Store format", readablePreference(store.profile?.format || "Retail store")],
      ["Product focus", readablePreference(store.profile?.primaryCategory || "Not provided")],
      ["Fulfillment", readablePreference(store.profile?.fulfillment || "Not provided")],
      ["Local area", store.profile?.catchmentNote || "Not provided"],
      ["Risk posture", readablePreference(preference.risk)],
      ["Primary objective", readablePreference(preference.objective)],
      ["Delivery rhythm", readablePreference(preference.delivery)],
      ["Alert policy", readablePreference(preference.alerts)],
    ].map(([label, value]) => `<div><dt>${label}</dt><dd>${value}</dd></div>`).join("");

    $("#riskPreference").value = preference.risk;
    $("#primaryObjective").value = preference.objective;
    $("#deliveryCadence").value = preference.delivery;
    $("#alertPreference").value = preference.alerts;
    $("#storeContextNote").value = preference.localNote;

    customDropdownInstances.get("riskPreference")?.update();
    customDropdownInstances.get("primaryObjective")?.update();
    customDropdownInstances.get("deliveryCadence")?.update();
    customDropdownInstances.get("alertPreference")?.update();
  }

  function saveAgentPreferences() {
    const store = currentStore();
    state.storePreferences[store.id] = {
      risk: $("#riskPreference").value,
      objective: $("#primaryObjective").value,
      delivery: $("#deliveryCadence").value,
      alerts: $("#alertPreference").value,
      localNote: $("#storeContextNote").value.trim(),
      savedAt: new Date().toISOString(),
    };
    buildModel();
    showToast(`Simulated preferences saved for ${store.name}.`);
  }

  function conversationResponse(questionType, customQuestion = "") {
    const store = currentStore();
    const model = state.model;
    const preference = currentPreference();
    const positive = [...model.drivers].sort((a, b) => b.value - a.value)[0];

    if (questionType === "confidence") {
      return `<b>${store.name} · ${model.confidence}% simulated confidence.</b> The interval is ${formatNumber(model.lower)}–${formatNumber(model.upper)} units. ${model.hasActivity ? "Workbook activity adds context, but it is not POS demand history." : "This is a cold-start case, so the result uses wider uncertainty and simulated cohort assumptions."}`;
    }
    if (questionType === "cart") {
      if (!model.cartAllowed) {
        return `<b>No cart is available in the ${model.state.replaceAll("_", " ")} state.</b> ${model.blockReason} The manager can inspect the evidence, but cannot approve or submit quantities.`;
      }
      return `<b>The cart follows the ${readablePreference(preference.objective).toLowerCase()} objective.</b> Quantities respect simulated pack and MOQ rules. The manager can edit, accept, override, or reject every line before the final demo approval.`;
    }
    if (questionType === "custom") {
      return `<b>Simulated answer for ${store.name}:</b> “${customQuestion}” is evaluated only against the active ${state.horizon}-day view. The strongest current driver is ${positive.name.toLowerCase()} (${positive.value >= 0 ? "+" : ""}${positive.value} units), with ${model.confidence}% simulated confidence. No live AI service was called.`;
    }
    return `<b>${positive.name} is the strongest simulated driver.</b> It contributes ${positive.value >= 0 ? "+" : ""}${positive.value} units to the ${state.horizon}-day result. The final outlook is ${formatNumber(model.finalDemand)} units versus a ${formatNumber(model.baseline)}-unit simulated BI-style baseline.`;
  }

  function showConversationAnswer(questionType, customQuestion = "") {
    const text = conversationResponse(questionType, customQuestion);
    const box = $("#conversationAnswer");
    box.innerHTML = `
      <div class="conversation-bubble">
        <p>${text}</p>
        <div class="conversation-provenance">✦ Grounded in active platform evidence · Deterministic simulation</div>
      </div>
    `;
    box.classList.remove("fade-in");
    void box.offsetWidth;
    box.classList.add("fade-in");
  }

  function narrativeVariant(store, model, variant = 0) {
    const mainPositive = [...model.drivers].sort((a, b) => b.value - a.value)[0];
    const mainNegative = [...model.drivers].sort((a, b) => a.value - b.value)[0];
    if (!model.cartAllowed) {
      return `${store.name} is in the ${model.state.replaceAll("_", " ").toLowerCase()} state. ${model.blockReason} No replenishment quantity is authorized from this evidence.`;
    }
    const variants = [
      `${store.name} is showing a ${model.state.toLowerCase()} outlook. The simulated ${state.horizon}-day result is ${formatNumber(model.finalDemand)} units, with ${mainPositive.name.toLowerCase()} providing the strongest positive contribution. Review the cart quantities against what you know about local demand.`,
      `The prototype starts from a ${formatNumber(model.baseline)}-unit baseline and applies a net ${model.adjustment >= 0 ? "increase" : "decrease"} of ${formatNumber(Math.abs(model.adjustment))} units. ${mainNegative.value < 0 ? `${mainNegative.name} offsets part of the uplift.` : "No strong opposing signal appears in this run."} The interval remains ${formatNumber(model.lower)} to ${formatNumber(model.upper)} units.`,
      `${model.hasActivity ? "Recent platform activity" : "A cold-start cohort profile"} anchors this simulation for ${store.name}. The explanation does not calculate or change quantities; it summarizes the generated baseline, market adjustments, uncertainty, and store constraints.`,
    ];
    return variants[variant % variants.length];
  }

  function xaiEvidence(model) {
    const references = [...new Set(model.drivers.map((driver) => driver.evidence).filter(Boolean))];
    const stateFlags = {
      READY: "No blocking anomaly",
      COLD_START: "Cold-start uncertainty",
      STALE: "Expired BI validity window",
      CONFLICTING_EVIDENCE: "Conflicting governed evidence",
      INSUFFICIENT_EVIDENCE: "No quantitative source",
    };
    return {
      source: model.sourceLabel,
      state: `${model.state.replaceAll("_", " ")} · ${stateFlags[model.state] || "Review required"}`,
      references: references.length ? references.join(" · ") : "No usable evidence reference",
    };
  }

  function renderOverview() {
    const store = currentStore();
    const model = state.model;
    const delta = model.baseline ? Math.round((model.adjustment / model.baseline) * 100) : 0;
    $("#overviewLocation").textContent = `${store.name} · ${store.region}, ${store.country}`;
    $("#welcomeTitle").textContent = `Good morning, ${state.manager.split(" ")[0]}.`;
    $("#overviewSubtitle").textContent = `${model.scenario.label}: ${model.sourceLabel}.`;
    $("#briefingHeadline").textContent = model.cartAllowed
      ? model.state === "COLD_START"
        ? "A wider review is needed before using this cold-start proposal."
        : `${model.dominantCategory.replaceAll("_", " ")} is the main signal to watch.`
      : `${model.state.replaceAll("_", " ")} requires attention before replenishment.`;
    $("#briefingText").textContent = narrativeVariant(store, model, 0);
    $("#briefingDemand").textContent = `${formatNumber(model.finalDemand)} units`;
    $("#briefingHorizon").textContent = `${state.horizon}-day simulated demand`;
    $("#briefingDelta").textContent = `${delta >= 0 ? "+" : ""}${delta}% versus simulated baseline`;

    const grossMargin = store.actuals.retailValue - store.actuals.procurement;
    const cards = [
      ["Platform activity", formatNumber(store.actuals.units), model.hasActivity ? `${store.actuals.orders} workbook orders` : "No recorded activity", false],
      ["Workbook retail value", formatCurrency(store.actuals.retailValue), model.hasActivity ? `Estimated margin ${formatCurrency(grossMargin)}` : "Unavailable for cold start", false],
      ["Simulated demand", `${formatNumber(model.finalDemand)} units`, `${state.horizon}-day interval ${model.lower}–${model.upper}`, true],
      ["Simulated cart", model.cartAllowed ? formatCurrency(cartTotals().total) : "Blocked", model.cartAllowed ? `${activeCartLines().length} lines awaiting review` : model.state.replaceAll("_", " "), true],
    ];
    $("#kpiGrid").innerHTML = cards.map(([label, value, note, simulated]) => `
      <article class="kpi-card">
        <small>${label} ${simulated ? '<i class="sim-label">SIM</i>' : ""}</small>
        <strong>${value}</strong>
        <span class="${simulated ? "positive" : ""}">${note}</span>
      </article>
    `).join("");

    renderInteractiveChart("overviewChart", "overviewChartTooltip", store.actuals.daily, model.forecast.slice(0, 10), true);
    $("#chartBasis").textContent = model.hasActivity
      ? "Historical line: workbook platform order activity. Outlook: simulation."
      : "No historical activity. Only a simulated cold-start outlook is shown.";

    const maxCategory = Math.max(...model.categories.map((category) => category.units), 1);
    $("#categoryList").innerHTML = model.categories.map((category) => `
      <div class="category-row">
        <b>${category.name.replaceAll("_", " ")}${category.simulated ? "*" : ""}</b>
        <div class="category-bar"><span style="width:${Math.max(7, (category.units / maxCategory) * 100)}%"></span></div>
        <span>${category.units}</span>
      </div>
    `).join("") + (model.categories.some((category) => category.simulated) ? '<p class="explanation-note">* Simulated category mix for the cold-start view.</p>' : "");

    $("#explanationLead").textContent = narrativeVariant(store, model, 1);
    $("#driverMiniList").innerHTML = model.drivers.slice(0, 3).map((driver) => `
      <div class="mini-driver"><span>${driver.name}</span><b class="${driver.value >= 0 ? "positive" : "negative"}">${driver.value >= 0 ? "+" : ""}${driver.value} units</b></div>
    `).join("");
    $("#overviewCartLines").textContent = String(activeCartLines().length);
    $("#overviewCartText").textContent = model.cartAllowed
      ? `${formatNumber(cartTotals().units)} units are proposed within simulated pack and MOQ constraints.`
      : `${model.blockReason} No quantity is proposed.`;
    $("#overviewCartStatus").textContent = model.cartAllowed ? "Manager Review" : "Blocked";
    $("#overviewCartStatus").className = `status ${model.cartAllowed ? "pending" : "blocked"}`;
    $("#overviewCartButtonText").textContent = model.cartAllowed
      ? "Review simulated cart"
      : "Review blocked state";
  }

  function renderForecast() {
    const store = currentStore();
    const model = state.model;
    $$("#horizonControl button").forEach((button) => {
      const active = Number(button.dataset.horizon) === state.horizon;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
    $("#forecastChartTitle").textContent = `${state.horizon}-day demand outlook`;
    $("#forecastState").textContent = model.state;
    $("#forecastState").className = `status ${model.scenario.tone === "warning" ? "pending" : model.scenario.tone}`;
    $("#forecastSummary").innerHTML = [
      ["Baseline", `${formatNumber(model.baseline)} units`],
      ["Platform adjustment", `${model.adjustment >= 0 ? "+" : ""}${formatNumber(model.adjustment)} units`],
      ["Final result", `${formatNumber(model.finalDemand)} units`],
      ["Uncertainty interval", `${formatNumber(model.lower)}–${formatNumber(model.upper)} units`],
    ].map(([label, value]) => `<div class="summary-chip"><small>${label}</small><strong>${value}</strong></div>`).join("");

    renderInteractiveChart("forecastChart", "forecastChartTooltip", store.actuals.daily, model.forecast, false);
    $("#forecastCallout").innerHTML = `<b>Uncertainty first:</b> the simulated interval is ${formatNumber(model.lower)}–${formatNumber(model.upper)} units. <b>Source:</b> ${model.sourceLabel}. ${model.limitations.length ? `<b>Limitations:</b> ${model.limitations.join("; ")}.` : "No additional scenario limitation."}`;

    const maxAbs = Math.max(...model.drivers.map((driver) => Math.abs(driver.value)), 1);
    $("#driverWaterfall").innerHTML = model.drivers.map((driver) => {
      const width = Math.max(7, (Math.abs(driver.value) / maxAbs) * 48);
      return `<div class="waterfall-row ${driver.value >= 0 ? "positive" : "negative"}" style="--bar-width:${width}%">
        <span>${driver.name}</span><div class="waterfall-track"><span style="width:${width}%"></span></div><b>${driver.value >= 0 ? "+" : ""}${driver.value}</b>
      </div>`;
    }).join("");
    $("#baselineValue").textContent = `${formatNumber(model.baseline)} units`;
    $("#hybridValue").textContent = `${formatNumber(model.finalDemand)} units`;
    $("#forecastNarrative").textContent = narrativeVariant(store, model, state.narrativeIndex);
    $("#forecastEvidenceList").innerHTML = model.drivers.slice(0, 3).map((driver) => `<li><b>${driver.name}</b> · ${driver.evidence} (${driver.value >= 0 ? "+" : ""}${driver.value} units)</li>`).join("");
    const xai = xaiEvidence(model);
    $("#xaiSource").textContent = xai.source;
    $("#xaiEvidenceState").textContent = xai.state;
    $("#xaiEvidenceRefs").textContent = xai.references;
    $("#confidenceValue").textContent = `${model.confidence}%`;
    $("#confidenceRing").style.setProperty("--confidence", `${model.confidence}%`);
    $("#confidenceText").textContent = model.cartAllowed
      ? `${model.state.replaceAll("_", " ")} prototype confidence. A manager must still review local context and constraints.`
      : `${model.state.replaceAll("_", " ")} blocks cart preparation. Confidence cannot override the evidence gate.`;
  }

  // Smooth spline interactive SVG chart with hover tooltip
  function renderInteractiveChart(containerId, tooltipId, actualRows, forecastRows, compact) {
    const container = $(`#${containerId}`);
    const tooltip = $(`#${tooltipId}`);
    if (!container) return;

    const width = compact ? 740 : 840;
    const height = compact ? 270 : 350;
    const pad = { left: 44, right: 24, top: 22, bottom: 36 };

    const actual = actualRows.map(([label, value]) => ({ label: shortDate(label), value: Number(value), isActual: true }));
    const forecast = forecastRows.map((point) => ({ label: point.label, value: Number(point.value), isActual: false }));
    const sequence = [...actual, ...forecast];
    if (!sequence.length) {
      container.innerHTML = "";
      return;
    }

    const max = Math.max(...sequence.map((point) => point.value), 10) * 1.16;
    const min = 0;
    const innerWidth = width - pad.left - pad.right;
    const innerHeight = height - pad.top - pad.bottom;

    const xFor = (index) => pad.left + (sequence.length === 1 ? innerWidth / 2 : (index / (sequence.length - 1)) * innerWidth);
    const yFor = (value) => pad.top + innerHeight - ((value - min) / (max - min)) * innerHeight;

    sequence.forEach((pt, idx) => {
      pt.x = xFor(idx);
      pt.y = yFor(pt.value);
    });

    const actualCoords = actual.map((_, idx) => ({ x: sequence[idx].x, y: sequence[idx].y }));
    const forecastOffset = actual.length ? actual.length - 1 : 0;
    const linkedForecast = actual.length
      ? [sequence[actual.length - 1], ...forecast]
      : forecast;

    const forecastCoords = linkedForecast.map((pt, idx) => ({
      x: sequence[idx + forecastOffset].x,
      y: sequence[idx + forecastOffset].y,
    }));

    const actualPathD = getSplinePath(actualCoords);
    const forecastPathD = getSplinePath(forecastCoords);

    // Confidence band paths
    const bandUpperCoords = forecastCoords.map((pt) => ({ x: pt.x, y: Math.max(pad.top, pt.y - 18) }));
    const bandLowerCoords = [...forecastCoords].reverse().map((pt) => ({ x: pt.x, y: Math.min(pad.top + innerHeight, pt.y + 18) }));
    const bandPathD = forecastCoords.length > 1
      ? `${getSplinePath(bandUpperCoords)} L ${bandLowerCoords[0].x.toFixed(1)},${bandLowerCoords[0].y.toFixed(1)} ${getSplinePath(bandLowerCoords).slice(1)} Z`
      : "";

    const dividerX = actual.length ? xFor(Math.max(0, actual.length - 1)) : pad.left;

    const step = Math.ceil(sequence.length / 6);
    const labels = sequence.map((point, index) => {
      const show = index === 0 || index === sequence.length - 1 || index % step === 0;
      return show ? `<text class="chart-axis" x="${point.x}" y="${height - 8}" text-anchor="middle">${point.label}</text>` : "";
    }).join("");

    const grids = [0, .33, .66, 1].map((ratio) => {
      const value = Math.round(max * (1 - ratio));
      const y = pad.top + innerHeight * ratio;
      return `<line class="chart-grid" x1="${pad.left}" y1="${y}" x2="${width - pad.right}" y2="${y}"/><text class="chart-axis" x="${pad.left - 8}" y="${y + 3}" text-anchor="end">${value}</text>`;
    }).join("");

    const dots = forecast.map((point, index) => {
      const realIdx = index + (actual.length ? actual.length : 0);
      return `<circle class="chart-dot" cx="${sequence[realIdx].x}" cy="${sequence[realIdx].y}" r="3.5"/>`;
    }).join("");

    container.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Workbook platform activity followed by a simulated forecast">
        <desc>Recorded platform activity followed by a simulated demand outlook in units. The shaded area represents uncertainty.</desc>
        ${grids}
        ${bandPathD ? `<path class="chart-area" d="${bandPathD}"/>` : ""}
        ${actualPathD ? `<path class="chart-actual" d="${actualPathD}"/>` : ""}
        ${forecastPathD ? `<path class="chart-forecast" d="${forecastPathD}"/>` : ""}
        <line class="chart-divider" x1="${dividerX}" y1="${pad.top}" x2="${dividerX}" y2="${pad.top + innerHeight}"/>
        ${dots}
        <g id="${containerId}-hover-group" style="display:none; pointer-events:none;">
          <line id="${containerId}-hover-line" stroke="#C74D26" stroke-width="1.5" stroke-dasharray="3 3" y1="${pad.top}" y2="${pad.top + innerHeight}"/>
          <circle id="${containerId}-hover-circle" r="5.5" fill="#ffffff" stroke="#C74D26" stroke-width="2.5"/>
        </g>
        ${labels}
      </svg>
    `;

    // Tooltip hover handling
    const svgElem = container.querySelector("svg");
    const hoverGroup = container.querySelector(`#${containerId}-hover-group`);
    const hoverLine = container.querySelector(`#${containerId}-hover-line`);
    const hoverCircle = container.querySelector(`#${containerId}-hover-circle`);

    if (svgElem && hoverGroup && hoverLine && hoverCircle && tooltip) {
      svgElem.addEventListener("mousemove", (e) => {
        const rect = svgElem.getBoundingClientRect();
        const mouseSvgX = ((e.clientX - rect.left) / rect.width) * width;

        let nearest = sequence[0];
        let minDist = Infinity;
        sequence.forEach((pt) => {
          const dist = Math.abs(pt.x - mouseSvgX);
          if (dist < minDist) {
            minDist = dist;
            nearest = pt;
          }
        });

        if (nearest) {
          hoverGroup.style.display = "block";
          hoverLine.setAttribute("x1", nearest.x);
          hoverLine.setAttribute("x2", nearest.x);
          hoverCircle.setAttribute("cx", nearest.x);
          hoverCircle.setAttribute("cy", nearest.y);

          const leftPercent = (nearest.x / width) * 100;
          const topPx = (nearest.y / height) * rect.height;

          tooltip.hidden = false;
          tooltip.style.left = `${leftPercent}%`;
          tooltip.style.top = `${topPx}px`;

          const lowerB = Math.max(0, Math.round(nearest.value * 0.82));
          const upperB = Math.round(nearest.value * 1.18);

          tooltip.innerHTML = `
            <b>${nearest.label}</b>
            <div class="tt-row">
              <span>${nearest.isActual ? "Recorded activity:" : "Simulated outlook:"}</span>
              <span><b>${nearest.value}</b> units</span>
            </div>
            ${!nearest.isActual ? `<div class="tt-row"><span>Interval bounds:</span><span>${lowerB} – ${upperB}</span></div>` : ""}
          `;
        }
      });

      svgElem.addEventListener("mouseleave", () => {
        hoverGroup.style.display = "none";
        tooltip.hidden = true;
      });
    }
  }

  function renderCart() {
    const policyNotice = $("#cartPolicyNotice");
    policyNotice.textContent = state.model.cartAllowed
      ? "Simulation proposal only. Review every line; final authenticated approval remains mandatory."
      : `${state.model.state.replaceAll("_", " ")}: ${state.model.blockReason}`;
    policyNotice.className = `cart-policy-notice ${state.model.cartAllowed ? "" : "blocked"}`;
    $("#simulateApproval").disabled = !state.model.cartAllowed;

    if (!state.model.cartAllowed) {
      $("#cartList").innerHTML = `
        <article class="panel action-panel blocked-state-card">
          <span class="status blocked">${state.model.state.replaceAll("_", " ")}</span>
          <h2>No replenishment proposal is available</h2>
          <p>${state.model.blockReason}</p>
          <ul>${state.model.limitations.map((item) => `<li>${item}</li>`).join("")}</ul>
          <button class="secondary-button" data-nav="evidence">Inspect evidence</button>
        </article>`;
      updateCartSummary();
      $("#cartNavCount").textContent = "0";
      return;
    }

    const lines = state.model.cart;
    $("#cartList").innerHTML = lines.length ? lines.map((line) => `
      <article class="cart-item ${line.decision} ${line.removed ? "removed" : ""}" data-line-id="${line.id}">
        <!-- 1. Header: Product identity, Status Badge, Pricing, Quick Remove -->
        <div class="cart-item-header">
          <div class="cart-product-badge">
            <div class="product-token">${line.name.charAt(0)}</div>
            <div class="cart-product-info">
              <div class="cart-title-row">
                <h3 class="product-name">${line.name}</h3>
                <span class="cart-line-badge ${line.decision}">${readablePreference(line.decision)}</span>
              </div>
              <div class="product-subtext">
                <span class="product-variant">${line.color}</span>
                <span class="product-sep">·</span>
                <span class="product-sku">SKU: ${line.sku}</span>
              </div>
            </div>
          </div>
          
          <div class="cart-item-financials">
            <div class="cart-cost-display">
              <span class="unit-rate">${formatCurrency(line.unitCost)} / unit</span>
              <strong class="line-total-cost">${formatCurrency(line.quantity * line.unitCost)}</strong>
            </div>
            <button class="remove-line-btn" data-line-action="${line.removed ? "restore" : "remove"}" title="${line.removed ? "Restore line" : "Exclude from proposal"}" aria-label="${line.removed ? "Restore" : "Remove"} ${line.name}">
              ${line.removed ? "↺" : "×"}
            </button>
          </div>
        </div>

        <!-- 2. Body: Telemetry & constraints pills + Quantity stepper -->
        <div class="cart-item-body">
          <div class="cart-telemetry-grid">
            <div class="telemetry-pill demand-pill">
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18M7 14l4-4 4 2 5-6"/></svg>
              <span>Demand: <b>${line.demand} units</b> <small>(${state.model.confidence}% conf)</small></span>
            </div>
            <div class="telemetry-pill constraint-pill">
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z"/></svg>
              <span>Stock: <b>${line.stock}</b> · Pack: <b>${line.pack}</b> · MOQ: <b>${line.moq}</b></span>
            </div>
            <div class="telemetry-pill delivery-pill">
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
              <span>${line.simulatedAvailability} · ${line.simulatedDelivery}</span>
            </div>
          </div>

          <div class="cart-stepper-box">
            <div class="stepper-wrap">
              <span class="stepper-label">Order quantity</span>
              <div class="qty-control" role="group" aria-label="Proposed quantity for ${line.name}">
                <button data-qty="minus" aria-label="Reduce ${line.name}" ${["rejected", "removed"].includes(line.decision) ? "disabled" : ""}>−</button>
                <output aria-label="${line.name} proposed quantity">${line.quantity}</output>
                <button data-qty="plus" aria-label="Increase ${line.name}" ${["rejected", "removed"].includes(line.decision) ? "disabled" : ""}>+</button>
                <span class="qty-unit-label">units</span>
              </div>
            </div>
            <span class="ai-proposal-baseline">AI baseline: <b>${line.originalQuantity} units</b></span>
          </div>
        </div>

        <!-- 3. Footer: Review action pills, override reason, audit trail -->
        <div class="cart-item-footer">
          <div class="line-review-actions" role="group" aria-label="Review ${line.name}">
            <button data-line-action="accept" class="decision-pill accept ${line.decision === "accepted" ? "active" : ""}">
              <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>
              <span>Accept</span>
            </button>
            <button data-line-action="override" class="decision-pill override ${line.decision === "overridden" ? "active" : ""}">
              <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
              <span>Override</span>
            </button>
            <button data-line-action="${line.decision === "rejected" ? "restore" : "reject"}" class="decision-pill reject ${line.decision === "rejected" ? "active" : ""}">
              <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
              <span>${line.decision === "rejected" ? "Restore" : "Reject"}</span>
            </button>
          </div>

          <div class="line-review-reason">
            <label for="reason-${line.id}">Override reason:</label>
            <div class="custom-select-container">
              <select id="reason-${line.id}" data-line-reason ${line.decision === "accepted" ? "disabled" : ""}>
                ${cartReasonOptions.map(([value, label]) => `<option value="${value}" ${line.reasonCode === value ? "selected" : ""}>${label}</option>`).join("")}
              </select>
            </div>
          </div>

          <details class="line-audit">
            <summary>Audit history · ${line.auditHistory.length}</summary>
            <ol>${line.auditHistory.map((event) => `<li>${event}</li>`).join("")}</ol>
          </details>
        </div>
      </article>
    `).join("") : '<article class="panel empty-state"><span class="empty-state-icon" aria-hidden="true">◎</span><h2>No lines remain</h2><p>Refresh the simulation to rebuild a proposed cart.</p><button class="secondary-button" id="rebuildCart">Refresh simulation</button></article>';
    $$("[data-line-reason]").forEach((select) => {
      buildCustomDropdown(select, select.parentElement);
    });
    updateCartSummary();
    $("#cartNavCount").textContent = String(activeCartLines().length);
  }

  function cartTotals() {
    const lines = activeCartLines();
    const subtotal = lines.reduce((sum, line) => sum + line.quantity * line.unitCost, 0);
    const fee = subtotal * .03;
    return {
      lines: lines.length,
      units: lines.reduce((sum, line) => sum + line.quantity, 0),
      subtotal,
      fee,
      total: subtotal + fee,
    };
  }

  function updateCartSummary() {
    const totals = cartTotals();
    $("#cartLineCount").textContent = String(totals.lines);
    $("#cartUnitCount").textContent = formatNumber(totals.units);
    $("#cartSubtotal").textContent = formatCurrency(totals.subtotal);
    $("#cartFee").textContent = formatCurrency(totals.fee);
    $("#cartTotal").textContent = formatCurrency(totals.total);
    const reviewed = state.model.cart.filter((line) => line.decision !== "pending").length;
    const excluded = state.model.cart.filter((line) => ["rejected", "removed"].includes(line.decision)).length;
    $("#cartReviewedCount").textContent = `${reviewed}/${state.model.cart.length}`;
    $("#cartExcludedCount").textContent = String(excluded);
  }

  function adjustCartLine(lineId, direction) {
    const line = state.model.cart.find((item) => item.id === lineId);
    if (!line) return;
    if (["rejected", "removed"].includes(line.decision)) return;
    const next = line.quantity + (direction === "plus" ? line.pack : -line.pack);
    if (next < line.moq) {
      showToast(`MOQ for ${line.name} is ${line.moq} units.`);
      return;
    }
    line.quantity = next;
    line.decision = line.quantity === line.originalQuantity ? "pending" : "overridden";
    line.decisionReason = line.decision === "overridden" ? "Manager quantity edit" : "";
    line.reasonCode = "";
    line.auditHistory.push(`QUANTITY EDITED · ${line.originalQuantity} → ${line.quantity} units · ${state.manager}`);
    renderCart();
    renderOverview();
  }

  function updateCartLineDecision(lineId, action) {
    const line = state.model.cart.find((item) => item.id === lineId);
    if (!line) return;
    const actionsRequiringReason = ["override", "reject", "remove"];
    if (actionsRequiringReason.includes(action) && !line.reasonCode) {
      showToast(`Choose a reason before you ${action} ${line.name}.`);
      return;
    }
    if (action === "accept") {
      if (line.quantity !== line.originalQuantity) {
        showToast("Changed quantities must be recorded as an override.");
        return;
      }
      line.decision = "accepted";
      line.decisionReason = "Accepted as proposed";
      line.reasonCode = "";
      line.removed = false;
    }
    if (action === "override") {
      line.decision = "overridden";
      line.decisionReason = readablePreference(line.reasonCode);
      line.removed = false;
    }
    if (action === "reject") {
      line.decision = "rejected";
      line.decisionReason = readablePreference(line.reasonCode);
      line.removed = false;
    }
    if (action === "remove") {
      line.decision = "removed";
      line.decisionReason = readablePreference(line.reasonCode);
      line.removed = true;
    }
    if (action === "restore") {
      line.decision = "pending";
      line.decisionReason = "";
      line.reasonCode = "";
      line.removed = false;
    }
    line.auditHistory.push(`${line.decision.toUpperCase()} · ${line.quantity} units · ${line.decisionReason || "Review reopened"} · ${state.manager}`);
    renderCart();
    renderOverview();
    showToast(`${line.name}: ${readablePreference(line.decision)}.`);
  }

  function renderAlerts() {
    const filter = state.alertFilter;
    $$("[data-alert-filter]").forEach((button) => {
      const active = button.dataset.alertFilter === filter;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
    const visible = state.model.alerts.filter((alert) => {
      if (filter === "all") return true;
      if (filter === "action") return alertNeedsAction(alert);
      if (filter === "snoozed") return alert.lifecycle === "SNOOZED";
      return alert.lifecycle === "RESOLVED";
    });
    const actionCount = state.model.alerts.filter(alertNeedsAction).length;
    const groupedEvents = state.model.alerts.reduce((sum, alert) => sum + alert.occurrenceCount, 0);
    $("#alertSummary").textContent = `${actionCount} require action · ${groupedEvents} events grouped into ${state.model.alerts.length} alerts`;
    $("#alertsList").innerHTML = visible.length ? visible.map((alert) => `
      <article class="alert-card ${alert.level} ${alert.lifecycle.toLowerCase()}" data-alert-id="${alert.id}">
        <div class="alert-severity" aria-hidden="true"></div>
        <div class="alert-copy">
          <div class="alert-title-row"><h2>${alert.title}</h2><span class="alert-lifecycle">${alert.lifecycle.replaceAll("_", " ")}</span></div>
          <p>${alert.text}</p>
          <p class="alert-recommendation"><b>Next:</b> ${alert.recommendedAction}</p>
          <div class="alert-meta"><span>${alert.level.toUpperCase()} · ${alert.priority}/100</span><span>${alert.type}</span><span>${alert.occurrenceCount} grouped event${alert.occurrenceCount === 1 ? "" : "s"}</span><span>${alert.time}</span></div>
          ${alert.snoozedUntil ? `<p class="alert-snooze">Suppressed for ${alert.snoozedUntil}; the condition remains active.</p>` : ""}
          <details class="alert-audit"><summary>Audit history · ${alert.auditHistory.length} events</summary><ol>${alert.auditHistory.map((event) => `<li>${event.replaceAll("_", " ")}</li>`).join("")}</ol></details>
        </div>
        <div class="alert-actions" role="group" aria-label="Actions for ${alert.title}">
          ${alert.lifecycle === "DELIVERED" ? '<button data-alert-action="acknowledge">Acknowledge</button>' : ""}
          ${["DELIVERED", "ACKNOWLEDGED"].includes(alert.lifecycle) ? '<button data-alert-action="snooze">Snooze 24h</button>' : ""}
          ${alert.lifecycle === "SNOOZED" ? '<button data-alert-action="resume">Resume</button>' : ""}
          ${!["RESOLVED", "EXPIRED"].includes(alert.lifecycle) ? '<button data-alert-action="resolve">Resolve</button>' : ""}
        </div>
      </article>
    `).join("") : '<article class="panel empty-state"><span class="empty-state-icon" aria-hidden="true">✓</span><h2>No alerts in this view</h2><p>Choose another filter or refresh the simulation.</p></article>';
    $("#alertNavCount").textContent = String(actionCount);
  }

  function updateAlert(alertId, action) {
    const alert = state.model.alerts.find((item) => item.id === alertId);
    if (!alert) return;
    const transitions = {
      acknowledge: "ACKNOWLEDGED",
      snooze: "SNOOZED",
      resume: "DELIVERED",
      resolve: "RESOLVED",
    };
    const nextLifecycle = transitions[action];
    if (!nextLifecycle) return;
    alert.lifecycle = nextLifecycle;
    alert.snoozedUntil = action === "snooze" ? "the next 24 hours" : null;
    alert.auditHistory.push(`${nextLifecycle} · ${state.manager} · simulated now`);
    renderAlerts();
    showToast(`Alert ${nextLifecycle.toLowerCase().replaceAll("_", " ")} in simulation mode.`);
  }

  function renderEvidence() {
    const store = currentStore();
    const model = state.model;
    const preference = currentPreference();
    $("#workbookEvidenceText").textContent = store.isPrototypeOnboarding
      ? `${store.name} was created through simulated onboarding. It has no linked platform or workbook activity and remains an explicit cold-start case.`
      : model.hasActivity
        ? `${store.name} has ${store.actuals.orders} eligible platform orders and ${formatNumber(store.actuals.units)} item units in the workbook snapshot.`
        : `${store.name} is an eligible retail store, but no order activity is present in the workbook snapshot.`;
    const profileBasis = store.isPrototypeOnboarding ? "Simulated onboarding" : "Workbook";
    const rows = [
      ["Store", store.name, profileBasis],
      ["Location", `${store.region}, ${store.country}`, profileBasis],
      ["Normalized type", "RETAIL_STORE", store.isPrototypeOnboarding ? "Simulated scope" : "Workbook filter"],
      ["Platform orders", formatNumber(store.actuals.orders), store.isPrototypeOnboarding ? "No linked activity" : "Workbook"],
      ["Platform item units", formatNumber(store.actuals.units), store.isPrototypeOnboarding ? "No linked activity" : "Workbook"],
      ["Retail value", formatCurrency(store.actuals.retailValue), store.isPrototypeOnboarding ? "No linked activity" : "Workbook"],
      ["Forecast state", model.state, "Simulation"],
      ["UX scenario", model.scenario.label, "Controlled fixture"],
      ["Quantitative source", model.sourceLabel, "Simulation contract"],
      ["Cart policy", model.cartAllowed ? "Manager review available" : "Blocked", "Deterministic evidence gate"],
      ["Forecast result", `${formatNumber(model.finalDemand)} units`, "Simulation"],
      ["Confidence", `${model.confidence}%`, "Simulation"],
      ["Store agent", `${store.name} Decision Agent`, "Simulation template"],
      ["Risk posture", readablePreference(preference.risk), "Manager preference"],
      ["Primary objective", readablePreference(preference.objective), "Manager preference"],
    ];
    $("#sourceSnapshot").innerHTML = `<table><caption class="sr-only">Evidence source snapshot for the selected store</caption><thead><tr><th scope="col">Field</th><th scope="col">Value</th><th scope="col">Basis</th></tr></thead><tbody>${rows.map((row) => `<tr><th scope="row">${row[0]}</th><td><b>${row[1]}</b></td><td>${row[2]}</td></tr>`).join("")}</tbody></table>`;
    $("#marketEvidenceSnapshot").innerHTML = model.drivers.map((driver) => `
      <article class="market-evidence-item">
        <div><b>${driver.name}</b><span>${driver.featureFamily || "Feature family undisclosed"}</span></div>
        <strong class="${driver.value >= 0 ? "positive" : "negative"}">${driver.value >= 0 ? "+" : ""}${driver.value} units</strong>
        <p>${driver.evidence}</p>
        <small>${driver.validity || "Validity not disclosed"} · ${driver.decay || "Decay not disclosed"}</small>
        <code>${driver.provenance || "sim:unavailable"} · ${driver.sourceVersion || "version unavailable"}</code>
      </article>
    `).join("");
    const disclosedFamilies = new Set(model.drivers.map((driver) => driver.featureFamily).filter(Boolean));
    $("#marketFamilyCoverage").textContent = `${disclosedFamilies.size}/${model.drivers.length} disclosed`;
    $("#marketFreshnessCoverage").textContent = `${model.drivers.filter((driver) => String(driver.validity || "").startsWith("Active")).length}/${model.drivers.length} active`;
    $("#marketConflictCount").textContent = model.state === "CONFLICTING_EVIDENCE" ? "1 family flagged" : "No family conflict";
    $("#marketAccuracyState").textContent = "Unavailable · no outcome labels";
  }

  function feedbackPasses(record) {
    return record.stateUnderstood
      && record.sourceUnderstood
      && record.actionUnderstood
      && record.helpfulness >= 3
      && record.ease >= 3;
  }

  function renderFeedback() {
    const scenario = currentScenario();
    if (!scenario) return;
    const existing = state.feedbackRecords.find((record) => record.scenarioId === scenario.id);
    $("#feedbackScenarioName").textContent = scenario.label;
    $("#feedbackScenarioState").textContent = scenario.state;
    $("#feedbackScenarioState").className = `status ${scenario.tone === "warning" ? "pending" : scenario.tone}`;
    $("#feedbackScenarioContext").textContent = `${scenario.summary} Source: ${scenario.sourceLabel}.`;

    $("#feedbackStateClear").value = existing?.stateUnderstood === false ? "no" : "yes";
    $("#feedbackSourceClear").value = existing?.sourceUnderstood === false ? "no" : "yes";
    $("#feedbackActionClear").value = existing?.actionUnderstood === false ? "no" : "yes";
    $("#feedbackHelpfulness").value = String(existing?.helpfulness || 4);
    $("#feedbackEase").value = String(existing?.ease || 4);
    $("#feedbackComment").value = existing?.comment || "";

    customDropdownInstances.get("feedbackStateClear")?.update();
    customDropdownInstances.get("feedbackSourceClear")?.update();
    customDropdownInstances.get("feedbackActionClear")?.update();
    customDropdownInstances.get("feedbackHelpfulness")?.update();
    customDropdownInstances.get("feedbackEase")?.update();

    const passed = state.feedbackRecords.filter(feedbackPasses).length;
    const completed = state.feedbackRecords.length;
    const needsReview = completed - passed;
    const overall = completed < uxScenarios.length
      ? "Incomplete"
      : needsReview
        ? "Needs changes"
        : "Ready for owner review";
    $("#feedbackOverallStatus").textContent = overall;
    $("#feedbackCompleted").textContent = `${completed}/${uxScenarios.length}`;
    $("#feedbackPassed").textContent = String(passed);
    $("#feedbackNeedsReview").textContent = String(needsReview);
    $("#feedbackNavCount").textContent = `${completed}/${uxScenarios.length}`;
    $("#feedbackResults").innerHTML = uxScenarios.map((item) => {
      const record = state.feedbackRecords.find((candidate) => candidate.scenarioId === item.id);
      const isPassed = record && feedbackPasses(record);
      const statusPill = record
        ? (isPassed ? '<span class="status">Pass</span>' : '<span class="status blocked">Needs review</span>')
        : '<span class="status pending">Pending</span>';
      return `<div class="feedback-result-row"><b>${item.label}</b>${statusPill}</div>`;
    }).join("");
  }

  function saveScenarioFeedback() {
    const scenario = currentScenario();
    const record = {
      scenarioId: scenario.id,
      stateUnderstood: $("#feedbackStateClear").value === "yes",
      sourceUnderstood: $("#feedbackSourceClear").value === "yes",
      actionUnderstood: $("#feedbackActionClear").value === "yes",
      helpfulness: Number($("#feedbackHelpfulness").value),
      ease: Number($("#feedbackEase").value),
      comment: $("#feedbackComment").value.trim().slice(0, 500),
      submittedAt: new Date().toISOString(),
      syntheticContext: true,
      canBeUsedAsDemandEvidence: false,
      authorizesPurchase: false,
    };
    const existingIndex = state.feedbackRecords.findIndex((item) => item.scenarioId === scenario.id);
    if (existingIndex >= 0) state.feedbackRecords[existingIndex] = record;
    else state.feedbackRecords.push(record);
    renderFeedback();
    showToast(`${scenario.label}: ${feedbackPasses(record) ? "passed" : "needs review"}.`);
  }

  function showToast(message) {
    const toast = $("#toast");
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add("visible");
    clearTimeout(showToast.timer);
    showToast.timer = setTimeout(() => toast.classList.remove("visible"), 2600);
  }

  function openApprovalModal() {
    if (!state.model.cartAllowed) {
      showToast(`${state.model.state.replaceAll("_", " ")} blocks cart approval.`);
      return;
    }
    const totals = cartTotals();
    if (!totals.lines) {
      showToast("Add at least one product line before simulating approval.");
      return;
    }
    const pending = activeCartLines().filter((line) => line.decision === "pending");
    if (pending.length) {
      showToast(`Review all cart lines first. ${pending.length} line${pending.length === 1 ? " is" : "s are"} still pending.`);
      return;
    }
    const unresolved = state.model.cart.filter((line) =>
      ["overridden", "rejected", "removed"].includes(line.decision) && !line.reasonCode
    );
    if (unresolved.length) {
      showToast(`Add a structured reason to ${unresolved.length} reviewed line${unresolved.length === 1 ? "" : "s"}.`);
      return;
    }
    const reference = `SIM-${currentStore().id}-${String(Date.now()).slice(-6)}`;
    const reason = readablePreference($("#cartDecisionReason").value);
    state.model.cartAuditHistory = state.model.cartAuditHistory || [];
    state.model.cartAuditHistory.push(`FINAL SIMULATION APPROVAL · ${state.manager} · ${totals.units} units · ${reason}`);
    $("#modalReference").textContent = `${reference} · ${totals.units} units · ${formatCurrency(totals.total)} · ${reason} · no PO submitted`;
    modalReturnFocus = document.activeElement;
    $("#approvalModal").hidden = false;
    document.body.classList.add("modal-open");
    requestAnimationFrame(() => $("#modalClose")?.focus());
  }

  function closeApprovalModal() {
    const modal = $("#approvalModal");
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    document.body.classList.remove("modal-open");
    modalReturnFocus?.focus();
    modalReturnFocus = null;
  }

  function bindEvents() {
    $$('[data-nav]').forEach((button) => button.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      navigate(button.dataset.nav);
    }));

    document.addEventListener("click", (event) => {
      const nav = event.target.closest("[data-nav]");
      if (nav && nav.dataset.nav) {
        event.preventDefault();
        navigate(nav.dataset.nav);
      }
    });

    $("#storeSelect").addEventListener("change", () => {
      updateStoreGlance();
      const instance = customDropdownInstances.get("storeSelect");
      if (instance) instance.update();
    });

    $("#loginForm").addEventListener("submit", async (event) => {
      event.preventDefault();
      const store = stores.find((item) => item.id === Number($("#storeSelect").value)) || stores[0];
      await requestDemoSession($("#managerName").value, store);
      await persistDemoProfile(store);
      openDashboard($("#managerName").value, $("#storeSelect").value);
    });

    $("#startOnboarding").addEventListener("click", showOnboarding);
    $("#cancelOnboarding").addEventListener("click", showExistingStoreLogin);
    $("#onboardingNext").addEventListener("click", () => {
      if (currentOnboardingStepIsValid()) setOnboardingStep(state.onboardingStep + 1);
    });
    $("#onboardingBack").addEventListener("click", () => setOnboardingStep(state.onboardingStep - 1));
    $("#onboardingForm").addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!currentOnboardingStepIsValid()) return;
      if (state.onboardingStep < 3) {
        setOnboardingStep(state.onboardingStep + 1);
        return;
      }
      const completeButton = $("#completeOnboarding");
      completeButton.disabled = true;
      try {
        await createOnboardedStore();
      } finally {
        completeButton.disabled = false;
      }
    });

    $("#activeStoreSelect").addEventListener("change", async (event) => {
      state.storeId = Number(event.target.value);
      state.round = 0;
      state.narrativeIndex = 0;
      await requestDemoSession(state.manager, currentStore());
      await persistDemoProfile(currentStore());
      resetBackendWorkflow();
      buildModel();
      showToast(`Switched to ${currentStore().name}.`);
    });

    $("#signOutButton").addEventListener("click", () => {
      state.demoSession = null;
      state.backendWorkflowResult = null;
      state.authMode = "browser-only";
      setDemoAuthStatus(
        "Browser-only simulation. The local authenticated adapter will be attempted when you continue.",
      );
      setSidebarOpen(false);
      $("#appView").hidden = true;
      $("#loginView").hidden = false;
      showExistingStoreLogin();
      $("#storeSelect").value = String(state.storeId);
      const instance = customDropdownInstances.get("storeSelect");
      if (instance) instance.update();
      updateStoreGlance();
      try {
        sessionStorage.removeItem("tanit_sense_session");
      } catch (e) {}
      window.scrollTo({ top: 0, behavior: "auto" });
      $("#loginTitle")?.focus();
    });

    $("#refreshSimulation").addEventListener("click", refreshSimulation);
    $("#runBackendWorkflow").addEventListener("click", executeBackendWorkflow);
    $("#refreshBackendResult").addEventListener("click", refreshBackendWorkflowResult);

    $("#uxScenarioSelect").addEventListener("change", (event) => {
      state.scenarioId = event.target.value;
      state.round = 0;
      state.narrativeIndex = 0;
      buildModel();
      showToast(`${currentScenario().label} scenario loaded.`);
    });

    $("#agentPreferenceForm").addEventListener("submit", (event) => {
      event.preventDefault();
      saveAgentPreferences();
    });

    $("#uxFeedbackForm").addEventListener("submit", (event) => {
      event.preventDefault();
      saveScenarioFeedback();
    });

    $$("[data-question]").forEach((button) => button.addEventListener("click", () => {
      showConversationAnswer(button.dataset.question);
    }));

    $("#conversationForm").addEventListener("submit", (event) => {
      event.preventDefault();
      const question = $("#conversationInput").value.trim();
      if (!question) {
        showToast("Enter a question for the simulated assistant.");
        return;
      }
      showConversationAnswer("custom", question);
    });

    $("#regenerateNarrative").addEventListener("click", () => {
      state.narrativeIndex = (state.narrativeIndex + 1) % 3;
      renderForecast();
      showToast("Another simulated explanation is shown.");
    });

    $("#horizonControl").addEventListener("click", (event) => {
      const button = event.target.closest("[data-horizon]");
      if (!button) return;
      state.horizon = Number(button.dataset.horizon);
      buildModel();
    });

    $("#cartList").addEventListener("click", (event) => {
      if (event.target.id === "rebuildCart") return refreshSimulation();
      const item = event.target.closest("[data-line-id]");
      if (!item) return;
      if (event.target.closest("[data-qty]")) adjustCartLine(item.dataset.lineId, event.target.closest("[data-qty]").dataset.qty);
      if (event.target.closest("[data-line-action]")) {
        updateCartLineDecision(item.dataset.lineId, event.target.closest("[data-line-action]").dataset.lineAction);
      }
    });

    $("#cartList").addEventListener("change", (event) => {
      const select = event.target.closest("[data-line-reason]");
      const item = event.target.closest("[data-line-id]");
      if (!select || !item) return;
      const line = state.model.cart.find((candidate) => candidate.id === item.dataset.lineId);
      if (!line) return;
      line.reasonCode = select.value;
      line.auditHistory.push(`REASON SELECTED · ${readablePreference(select.value)} · ${state.manager}`);
    });

    $("#simulateApproval").addEventListener("click", openApprovalModal);
    $("#modalClose").addEventListener("click", closeApprovalModal);
    $("#modalDone").addEventListener("click", () => {
      closeApprovalModal();
      navigate("overview");
    });

    $("#approvalModal").addEventListener("click", (event) => {
      if (event.target === $("#approvalModal")) closeApprovalModal();
    });

    $("#alertsList").addEventListener("click", (event) => {
      const button = event.target.closest("[data-alert-action]");
      const card = event.target.closest("[data-alert-id]");
      if (button && card) updateAlert(card.dataset.alertId, button.dataset.alertAction);
    });

    $$("[data-alert-filter]").forEach((button) => button.addEventListener("click", () => {
      state.alertFilter = button.dataset.alertFilter;
      renderAlerts();
    }));

    $("#mobileMenu").addEventListener("click", () => setSidebarOpen(!$(".sidebar").classList.contains("open")));
    $("#sidebarBackdrop").addEventListener("click", () => setSidebarOpen(false));

    document.addEventListener("keydown", (event) => {
      const modal = $("#approvalModal");
      if (event.key === "Tab" && modal && !modal.hidden) {
        const focusable = [...modal.querySelectorAll('button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')];
        if (focusable.length) {
          const first = focusable[0];
          const last = focusable[focusable.length - 1];
          if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
          } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
          }
        }
      }
      if (event.key === "Escape") {
        closeApprovalModal();
        closeAllDropdowns();
        setSidebarOpen(false);
      }
    });

    document.addEventListener("click", (event) => {
      const sidebar = $(".sidebar");
      if (sidebar && sidebar.classList.contains("open")) {
        if (!event.target.closest(".sidebar") && !event.target.closest("#mobileMenu")) {
          setSidebarOpen(false);
        }
      }
    });
  }

  populateStoreSelectors();
  initializeAllDropdowns();
  bindEvents();

  let autoOpen = true;
  try {
    const saved = sessionStorage.getItem("tanit_sense_session");
    if (saved) {
      const data = JSON.parse(saved);
      openDashboard(data.manager || "Sarah Ben Salem", data.storeId || 61);
      if (data.page) navigate(data.page);
      autoOpen = false;
    }
  } catch (e) {}
  if (autoOpen) {
    openDashboard("Sarah Ben Salem", 61);
  }
  })();
}
