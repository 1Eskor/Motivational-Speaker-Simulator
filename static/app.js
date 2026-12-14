(() => {
  "use strict";

  const WEIGHT_LABELS = {
    audience_relevance: "Audience",
    objective_completion: "Objectives",
    structure_and_clarity: "Structure",
    storytelling_and_rhetoric: "Rhetoric",
    vocal_delivery: "Vocal",
    emotional_or_comedic_effectiveness: "Emotion/Comedy",
  };

  const state = {
    health: null,
    categories: [],
    catalog: null, // 4-component motivational catalog + 100 twists
    deliveryStylePresets: [],
    legacyLockId: "lock_legacy_motivational_v1",
    benchmarkLocks: [],
    activeLock: null,

    // Canonical synchronized Motivational Speaking scenario state
    selectedAudienceId: null,
    selectedSituationId: null,
    selectedMissionId: null,
    selectedScenarioId: "mot_custom",
    speechMode: "prepared",
    difficulty: "medium",
    twistCount: 2,
    twists: [],
    objectives: [],
    activeWeights: null,
    activeRubricVersion: "v2.1.0-motivational-twists",
    recommendedSpeechSec: 90,

    // Prep timer
    prepSecondsRemaining: 45,
    prepInterval: null,

    // Recording & audio clip
    mediaRecorder: null,
    mediaStream: null,
    audioContext: null,
    analyser: null,
    meterRaf: null,
    recChunks: [],
    recStartMs: 0,
    recTimerInterval: null,
    audioBlob: null,
    audioFilename: null,
    audioDurationSec: null,
    audioObjectUrl: null,
    pendingIdempotencyKey: null,

    // Active saved recording & evaluation
    currentRecording: null,
    currentEvaluation: null,
    loadingInterval: null,

    // Benchmark view
    recordings: [],
    selectedBenchmarkId: null,
  };

  const $ = (id) => document.getElementById(id);

  // ==================== INIT ====================
  async function init() {
    bindEvents();
    await Promise.all([loadHealth(), loadCategoriesAndCatalog(), loadBenchmarkLocks()]);
    await generateScenarioFromBackend();
  }

  function bindEvents() {
    $("tabSimulator").addEventListener("click", () => switchTab("simulator"));
    $("tabBenchmark").addEventListener("click", () => switchTab("benchmark"));

    // Benchmark Lock bar
    $("benchmarkLockSelect").addEventListener("change", (e) => applyBenchmarkLock(e.target.value));
    $("createLockBtn").addEventListener("click", createBenchmarkLockFromCurrent);
    $("unlockBtn").addEventListener("click", () => applyBenchmarkLock(""));
    $("loadLegacyBtn").addEventListener("click", () => applyBenchmarkLock(state.legacyLockId));

    // 4-Component Motivational Scenario Builder
    $("generateScenarioBtn").addEventListener("click", () => generateScenarioFromBackend());
    $("audiencePresetSelect").addEventListener("change", onAudienceChanged);
    $("situationPresetSelect").addEventListener("change", onSituationChanged);
    $("missionPresetSelect").addEventListener("change", onMissionChanged);

    // Twist count (0..4)
    $("twistCountToggle").addEventListener("click", async (e) => {
      if (state.activeLock) return;
      const btn = e.target.closest("[data-twists]");
      if (!btn) return;
      const targetCount = parseInt(btn.dataset.twists, 10);
      await setTwistCount(targetCount);
    });

    // Mode & difficulty
    $("modeToggle").addEventListener("click", (e) => {
      if (state.activeLock) return;
      const btn = e.target.closest("[data-mode]");
      if (!btn) return;
      state.speechMode = btn.dataset.mode;
      updateSegmented("modeToggle", "mode", state.speechMode);
      resetPrepTimer();
    });
    $("difficultyToggle").addEventListener("click", (e) => {
      if (state.activeLock) return;
      const btn = e.target.closest("[data-difficulty]");
      if (!btn) return;
      state.difficulty = btn.dataset.difficulty;
      updateSegmented("difficultyToggle", "difficulty", state.difficulty);
      resetPrepTimer();
      renderActiveWeights();
    });

    $("addObjectiveBtn").addEventListener("click", addCustomObjective);
    $("newObjectiveInput").addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        addCustomObjective();
      }
    });

    // Prep timer
    $("prepStartBtn").addEventListener("click", togglePrepTimer);
    $("prepSkipBtn").addEventListener("click", () => {
      stopPrepTimer();
      state.prepSecondsRemaining = 0;
      renderPrepTimer();
    });
    $("prepResetBtn").addEventListener("click", resetPrepTimer);

    // Recording & upload
    $("startRecBtn").addEventListener("click", startRecording);
    $("stopRecBtn").addEventListener("click", stopRecording);
    $("audioUploadInput").addEventListener("change", handleAudioUpload);
    $("clearAudioBtn").addEventListener("click", clearAudioClip);

    // Evaluate & Re-evaluate
    $("analyzeBtn").addEventListener("click", analyzeNewSpeech);
    $("reEvaluateBtn").addEventListener("click", () => reEvaluateCurrent());
    $("resReEvaluateBtn").addEventListener("click", () => reEvaluateCurrent());
    $("resOpenBenchmarkBtn").addEventListener("click", () => {
      if (state.currentRecording) switchTab("benchmark", state.currentRecording.id);
    });
    $("resDeleteRecordingBtn").addEventListener("click", () => {
      if (state.currentRecording) deleteRecordingAudioById(state.currentRecording.id, true);
    });
    $("dismissErrorBtn").addEventListener("click", hideError);

    // Benchmark view
    $("refreshRecordingsBtn").addEventListener("click", loadRecordingsList);
    $("bmFilterCategory").addEventListener("change", loadRecordingsList);
    $("bmFilterLock").addEventListener("change", loadRecordingsList);
    $("bmRunBtn").addEventListener("click", runBenchmark);
    $("saveHumanRatingBtn").addEventListener("click", saveHumanRating);
    $("saveMetadataBtn").addEventListener("click", saveRecordingMetadata);
    $("bmDeleteBtn").addEventListener("click", () => {
      if (state.selectedBenchmarkId) deleteRecordingAudioById(state.selectedBenchmarkId, false);
    });
  }

  function updateSegmented(containerId, attr, value) {
    const container = $(containerId);
    container.querySelectorAll(".seg-btn").forEach((b) => {
      b.classList.toggle("active", String(b.dataset[attr]) === String(value));
    });
  }

  function switchTab(tab, focusRecordingId = null) {
    const isSim = tab === "simulator";
    $("tabSimulator").classList.toggle("active", isSim);
    $("tabBenchmark").classList.toggle("active", !isSim);
    $("viewSimulator").classList.toggle("hidden", !isSim);
    $("viewBenchmark").classList.toggle("hidden", isSim);

    if (!isSim) {
      loadBenchmarkLocks().then(() =>
        loadRecordingsList().then(() => {
          if (focusRecordingId) selectBenchmarkRecording(focusRecordingId);
        })
      );
    }
  }

  // ==================== API LOADERS ====================
  async function loadHealth() {
    try {
      const res = await fetch("/api/health");
      const data = await res.json();
      state.health = data;
      state.legacyLockId = data.legacy_benchmark_lock_id || "lock_legacy_motivational_v1";
      $("systemStatusMeta").textContent =
        `Model: ${data.model} • Motivational MVP + Unity API • Key: ${data.api_key_configured ? "Configured" : "Missing"}`;
      $("reasoningEffortSelect").value = data.default_reasoning_effort || "low";
      $("bmEffortSelect").value = data.default_reasoning_effort || "low";
      $("apiKeyBanner").classList.toggle("hidden", data.api_key_configured);
    } catch {
      $("systemStatusMeta").textContent = "Backend unreachable";
    }
  }

  async function loadCategoriesAndCatalog() {
    const [catRes, motRes] = await Promise.all([
      fetch("/api/categories"),
      fetch("/api/motivational/catalog"),
    ]);
    const catData = await catRes.json();
    const motData = await motRes.json();

    state.categories = catData.categories || [];
    state.deliveryStylePresets = catData.delivery_style_presets || [];
    state.catalog = motData;

    // Populate Benchmark filter dropdown (preserves all categories for historical analytics)
    const bmCatFilter = $("bmFilterCategory");
    bmCatFilter.innerHTML = `<option value="">All Categories</option>`;
    state.categories.forEach((cat) => {
      const fOpt = document.createElement("option");
      fOpt.value = cat.id;
      fOpt.textContent = cat.name;
      bmCatFilter.appendChild(fOpt);
    });

    // Populate delivery style presets datalist
    const dl = $("deliveryStylePresets");
    dl.innerHTML = "";
    state.deliveryStylePresets.forEach((preset) => {
      const opt = document.createElement("option");
      opt.value = preset;
      dl.appendChild(opt);
    });

    // Populate Audience dropdown
    const aSel = $("audiencePresetSelect");
    aSel.innerHTML = "";
    (motData.audiences || []).forEach((a) => {
      const opt = document.createElement("option");
      opt.value = a.id;
      opt.textContent = `${a.label} (${a.crowd_size.toLocaleString()}) — ${a.profession_or_group}`;
      aSel.appendChild(opt);
    });
  }

  async function loadBenchmarkLocks() {
    const res = await fetch("/api/benchmark-locks");
    const data = await res.json();
    state.benchmarkLocks = data.locks || [];

    const lockSel = $("benchmarkLockSelect");
    const bmLockFilter = $("bmFilterLock");
    const prevSel = state.activeLock ? state.activeLock.id : lockSel.value;
    const prevFilter = bmLockFilter.value;

    lockSel.innerHTML = `<option value="">Unlocked — Motivational Speaking MVP</option>`;
    bmLockFilter.innerHTML = `<option value="">All Benchmark Locks</option>`;

    state.benchmarkLocks.forEach((lk) => {
      const label = `${lk.is_legacy_preset ? "[Legacy] " : "🔒 "}${lk.name} (${lk.rubric_version} • ${lk.reasoning_effort})`;
      const opt = document.createElement("option");
      opt.value = lk.id;
      opt.textContent = label;
      lockSel.appendChild(opt);

      const fOpt = document.createElement("option");
      fOpt.value = lk.id;
      fOpt.textContent = `${lk.name} (${lk.recording_count} rec)`;
      bmLockFilter.appendChild(fOpt);
    });

    if (prevSel && state.benchmarkLocks.some((l) => l.id === prevSel)) lockSel.value = prevSel;
    if (prevFilter && state.benchmarkLocks.some((l) => l.id === prevFilter)) bmLockFilter.value = prevFilter;
  }

  // ==================== 4-COMPONENT SYNCHRONIZED SCENARIO ENGINE ====================
  function getCompatibleSituationsLocal(audienceId) {
    const aud = (state.catalog.audiences || []).find((a) => a.id === audienceId);
    if (!aud) return state.catalog.situations || [];
    const tags = new Set(aud.tags || []);
    const matched = (state.catalog.situations || []).filter((s) => (s.tags || []).some((t) => tags.has(t)));
    return matched.length ? matched : state.catalog.situations || [];
  }

  function getCompatibleMissionsLocal(audienceId, situationId) {
    const aud = (state.catalog.audiences || []).find((a) => a.id === audienceId);
    const sit = (state.catalog.situations || []).find((s) => s.id === situationId);
    const aTags = new Set((aud && aud.tags) || []);
    const sTags = new Set((sit && sit.tags) || []);
    const missions = state.catalog.speech_missions || [];
    const both = missions.filter(
      (m) => (m.tags || []).some((t) => aTags.has(t)) && (m.tags || []).some((t) => sTags.has(t))
    );
    if (both.length) return both;
    const anyMatch = missions.filter((m) => (m.tags || []).some((t) => aTags.has(t) || sTags.has(t)));
    return anyMatch.length ? anyMatch : missions;
  }

  function populateCompatibleDropdowns(audienceId, preferredSitId = null, preferredMisId = null) {
    const situations = getCompatibleSituationsLocal(audienceId);
    const sSel = $("situationPresetSelect");
    sSel.innerHTML = "";
    situations.forEach((s) => {
      const opt = document.createElement("option");
      opt.value = s.id;
      opt.textContent = s.label;
      sSel.appendChild(opt);
    });
    const chosenSit = situations.find((s) => s.id === preferredSitId) || situations[0];
    state.selectedSituationId = chosenSit ? chosenSit.id : null;
    if (chosenSit) sSel.value = chosenSit.id;

    const missions = getCompatibleMissionsLocal(audienceId, state.selectedSituationId);
    const mSel = $("missionPresetSelect");
    mSel.innerHTML = "";
    missions.forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m.id;
      opt.textContent = m.label;
      mSel.appendChild(opt);
    });
    const chosenMis = missions.find((m) => m.id === preferredMisId) || missions[0];
    state.selectedMissionId = chosenMis ? chosenMis.id : null;
    if (chosenMis) mSel.value = chosenMis.id;
  }

  function syncVisibleFieldsFromSelections() {
    if (!state.catalog || state.activeLock) return;
    const aud = (state.catalog.audiences || []).find((a) => a.id === state.selectedAudienceId);
    const sit = (state.catalog.situations || []).find((s) => s.id === state.selectedSituationId);
    const mis = (state.catalog.speech_missions || []).find((m) => m.id === state.selectedMissionId);
    if (!aud || !sit || !mis) return;

    state.selectedScenarioId = `mot_${aud.id}_${sit.id}_${mis.id}`;
    $("audiencePresetSelect").value = aud.id;
    $("situationPresetSelect").value = sit.id;
    $("missionPresetSelect").value = mis.id;

    $("scenarioTitleInput").value = `${mis.label} — ${aud.label}`;
    $("crowdSizeInput").value = aud.crowd_size;
    $("audienceDescInput").value = `${aud.description} Situation: ${sit.description} Characteristics: ${aud.characteristics}`;
    $("scenarioSummaryText").textContent = `${sit.label}: ${mis.description}`;

    state.objectives = [...(mis.objectives || [])];
    renderObjectives();
    renderActiveWeights();
  }

  function onAudienceChanged() {
    if (state.activeLock) return;
    state.selectedAudienceId = $("audiencePresetSelect").value;
    populateCompatibleDropdowns(state.selectedAudienceId);
    syncVisibleFieldsFromSelections();
  }

  function onSituationChanged() {
    if (state.activeLock) return;
    state.selectedSituationId = $("situationPresetSelect").value;
    populateCompatibleDropdowns(state.selectedAudienceId, state.selectedSituationId, state.selectedMissionId);
    syncVisibleFieldsFromSelections();
  }

  function onMissionChanged() {
    if (state.activeLock) return;
    state.selectedMissionId = $("missionPresetSelect").value;
    syncVisibleFieldsFromSelections();
  }

  async function generateScenarioFromBackend() {
    if (state.activeLock) return;
    const res = await fetch("/api/unity/v1/scenarios/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        difficulty: state.difficulty,
        speech_mode: state.speechMode,
        twist_count: state.twistCount,
      }),
    });
    if (!res.ok) return;
    const gen = await res.json();

    state.selectedAudienceId = gen.audience.id;
    populateCompatibleDropdowns(gen.audience.id, gen.situation.id, gen.speech_mission.id);
    state.selectedScenarioId = gen.scenario_id;
    state.twists = gen.twists || [];
    state.twistCount = state.twists.length;
    state.objectives = gen.objectives || [];
    state.activeWeights = { ...gen.scoring_weights };
    state.activeRubricVersion = gen.rubric_version;
    state.recommendedSpeechSec = gen.recommended_speech_seconds || 90;

    $("audiencePresetSelect").value = gen.audience.id;
    $("situationPresetSelect").value = gen.situation.id;
    $("missionPresetSelect").value = gen.speech_mission.id;
    $("scenarioTitleInput").value = gen.scenario_title;
    $("crowdSizeInput").value = gen.crowd_size;
    $("audienceDescInput").value = gen.audience_description;
    $("scenarioSummaryText").textContent = gen.summary;
    $("deliveryExpInput").value = gen.delivery_expectations;
    $("evalCriteriaInput").value = gen.evaluation_criteria;
    $("emotionalTargetInput").value = gen.emotional_or_comedic_target;
    $("rubricVersionBadge").textContent = gen.rubric_version;

    updateSegmented("twistCountToggle", "twists", state.twistCount);
    renderTwists();
    renderObjectives();
    renderActiveWeights();
    stopPrepTimer();
    state.prepSecondsRemaining = gen.prep_seconds;
    renderPrepTimer();
  }

  async function setTwistCount(targetCount) {
    const count = Math.max(0, Math.min(4, targetCount));
    state.twistCount = count;
    updateSegmented("twistCountToggle", "twists", count);

    if (count < state.twists.length) {
      state.twists = state.twists.slice(0, count);
      renderTwists();
      return;
    }
    while (state.twists.length < count) {
      const excludeIds = state.twists.map((t) => t.id);
      const res = await fetch("/api/unity/v1/twists/reroll", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ exclude_ids: excludeIds }),
      });
      if (!res.ok) break;
      const data = await res.json();
      if (data.twist) state.twists.push(data.twist);
    }
    renderTwists();
  }

  async function rerollTwistAt(index) {
    if (state.activeLock) return;
    const excludeIds = state.twists.map((t) => t.id);
    const res = await fetch("/api/unity/v1/twists/reroll", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ exclude_ids: excludeIds }),
    });
    if (!res.ok) return;
    const data = await res.json();
    if (data.twist) {
      state.twists[index] = data.twist;
      renderTwists();
    }
  }

  function renderTwists() {
    const list = $("twistsList");
    list.innerHTML = "";
    if (!state.twists.length) {
      const li = document.createElement("li");
      li.className = "hint";
      li.textContent = "0 twists selected — pure motivational speaking mode.";
      list.appendChild(li);
      return;
    }
    const catLabels = (state.catalog && state.catalog.twist_categories) || {};
    state.twists.forEach((tw, idx) => {
      const li = document.createElement("li");
      const left = document.createElement("div");
      left.className = "twist-text-wrap";
      left.innerHTML = `
        <span class="badge">${escapeHtml(catLabels[tw.category] || tw.category)}</span>
        <span>${escapeHtml(tw.text)}</span>
      `;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-ghost btn-xs";
      btn.textContent = "↻ Reroll";
      btn.disabled = Boolean(state.activeLock);
      btn.addEventListener("click", () => rerollTwistAt(idx));
      li.appendChild(left);
      li.appendChild(btn);
      list.appendChild(li);
    });
  }

  function renderActiveWeights() {
    const el = $("activeWeightsPills");
    el.innerHTML = "";
    const weights = state.activeWeights || (state.catalog && state.catalog.scoring_weights) || {};
    Object.entries(weights).forEach(([k, v]) => {
      const span = document.createElement("span");
      span.className = "weight-pill";
      span.textContent = `${WEIGHT_LABELS[k] || k}: ${Math.round(Number(v) * 100)}%`;
      el.appendChild(span);
    });
    const diffCfg = state.catalog && state.catalog.difficulties && state.catalog.difficulties[state.difficulty];
    const targetSec = (diffCfg && diffCfg.recommended_speech_seconds) || state.recommendedSpeechSec || 90;
    $("recommendedDurationHint").textContent = `Target speech: ~${targetSec}s`;
  }

  // ==================== BENCHMARK LOCKING ====================
  function applyBenchmarkLock(lockId) {
    if (!lockId) {
      state.activeLock = null;
      $("benchmarkLockSelect").value = "";
      $("benchmarkLockBar").classList.remove("locked");
      $("lockActiveBadge").classList.add("hidden");
      $("unlockBtn").classList.add("hidden");
      setScenarioInputsLocked(false);
      return;
    }

    const lock = state.benchmarkLocks.find((l) => l.id === lockId);
    if (!lock) return;

    state.activeLock = lock;
    $("benchmarkLockSelect").value = lock.id;
    $("benchmarkLockBar").classList.add("locked");
    $("lockActiveBadge").classList.remove("hidden");
    $("unlockBtn").classList.remove("hidden");
    $("lockMetaSummary").textContent =
      `${lock.rubric_version} • model=${lock.model} • effort=${lock.reasoning_effort} • prompt#${lock.prompt_hash}`;

    state.selectedScenarioId = lock.scenario_id;
    state.speechMode = lock.speech_mode;
    state.difficulty = lock.difficulty;
    state.objectives = [...(lock.objectives || [])];
    state.twists = [];
    state.twistCount = 0;
    state.activeWeights = { ...lock.scoring_weights };
    state.activeRubricVersion = lock.rubric_version;

    $("scenarioTitleInput").value = lock.scenario_title;
    $("crowdSizeInput").value = lock.crowd_size;
    $("audienceDescInput").value = lock.audience_description;
    $("deliveryExpInput").value = lock.delivery_expectations || "";
    $("evalCriteriaInput").value = lock.evaluation_criteria || "";
    $("emotionalTargetInput").value = lock.emotional_or_comedic_target || "";
    $("reasoningEffortSelect").value = lock.reasoning_effort;
    $("rubricVersionBadge").textContent = lock.rubric_version;
    $("scenarioSummaryText").textContent = lock.description || "Frozen Benchmark Lock active.";

    updateSegmented("modeToggle", "mode", state.speechMode);
    updateSegmented("difficultyToggle", "difficulty", state.difficulty);
    updateSegmented("twistCountToggle", "twists", 0);
    renderTwists();
    renderActiveWeights();
    renderObjectives();
    setScenarioInputsLocked(true);
  }

  function setScenarioInputsLocked(locked) {
    const panel = $("scenarioPanel");
    panel.classList.toggle("is-locked", locked);
    const ids = [
      "generateScenarioBtn",
      "audiencePresetSelect",
      "situationPresetSelect",
      "missionPresetSelect",
      "scenarioTitleInput",
      "crowdSizeInput",
      "audienceDescInput",
      "deliveryExpInput",
      "evalCriteriaInput",
      "emotionalTargetInput",
      "newObjectiveInput",
      "addObjectiveBtn",
      "reasoningEffortSelect",
    ];
    ids.forEach((id) => {
      const el = $(id);
      if (el) el.disabled = locked;
    });
    panel.querySelectorAll(".seg-btn, .remove-obj, .twists-list button").forEach((b) => {
      b.disabled = locked;
    });
  }

  async function createBenchmarkLockFromCurrent() {
    const defaultName = `${$("scenarioTitleInput").value.trim() || "Motivational Benchmark"} (${state.difficulty})`;
    const name = prompt("Name this Benchmark Lock (freezes scenario, objectives, weights, model, reasoning effort & exact prompt):", defaultName);
    if (!name || !name.trim()) return;

    const payload = {
      name: name.trim(),
      description: `Locked motivational benchmark (${state.difficulty} / ${state.speechMode})`,
      category_id: "motivational_speaking",
      scenario_id: state.selectedScenarioId,
      scenario_title: $("scenarioTitleInput").value.trim() || "Motivational Speech",
      speech_mode: state.speechMode,
      difficulty: state.difficulty,
      audience_description: $("audienceDescInput").value.trim() || "General audience",
      crowd_size: Math.max(1, parseInt($("crowdSizeInput").value, 10) || 100),
      delivery_expectations: $("deliveryExpInput").value.trim(),
      evaluation_criteria: $("evalCriteriaInput").value.trim(),
      emotional_or_comedic_target: $("emotionalTargetInput").value.trim(),
      objectives: state.objectives,
      scoring_weights: state.activeWeights || (state.health && state.health.weights),
      rubric_version: state.activeRubricVersion,
      model: (state.health && state.health.model) || "gpt-6.3-astra",
      reasoning_effort: $("reasoningEffortSelect").value,
    };

    const res = await fetch("/api/benchmark-locks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      showError("Could Not Create Benchmark Lock", data.detail || "Validation error");
      return;
    }
    await loadBenchmarkLocks();
    applyBenchmarkLock(data.lock.id);
  }

  function addCustomObjective() {
    if (state.activeLock) return;
    const input = $("newObjectiveInput");
    const text = input.value.trim();
    if (!text) return;
    state.objectives.push(text);
    input.value = "";
    renderObjectives();
  }

  function renderObjectives() {
    const list = $("objectivesList");
    list.innerHTML = "";
    if (!state.objectives.length) {
      const li = document.createElement("li");
      li.className = "hint";
      li.textContent = "No objectives set.";
      list.appendChild(li);
      return;
    }
    state.objectives.forEach((obj, idx) => {
      const li = document.createElement("li");
      const span = document.createElement("span");
      span.textContent = `${idx + 1}. ${obj}`;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "remove-obj";
      btn.title = "Remove objective";
      btn.textContent = "×";
      btn.disabled = Boolean(state.activeLock);
      btn.addEventListener("click", () => {
        if (state.activeLock) return;
        state.objectives.splice(idx, 1);
        renderObjectives();
      });
      li.appendChild(span);
      li.appendChild(btn);
      list.appendChild(li);
    });
  }

  // ==================== PREP TIMER ====================
  function getDefaultPrepSeconds() {
    const diffCfg = state.catalog && state.catalog.difficulties && state.catalog.difficulties[state.difficulty];
    if (!diffCfg) return 45;
    return state.speechMode === "improvised"
      ? diffCfg.prep_seconds_improvised
      : diffCfg.prep_seconds_prepared;
  }

  function resetPrepTimer() {
    stopPrepTimer();
    state.prepSecondsRemaining = getDefaultPrepSeconds();
    renderPrepTimer();
  }

  function stopPrepTimer() {
    if (state.prepInterval) {
      clearInterval(state.prepInterval);
      state.prepInterval = null;
    }
    $("prepStartBtn").textContent = "Start Prep";
  }

  function togglePrepTimer() {
    if (state.prepInterval) {
      stopPrepTimer();
      return;
    }
    if (state.prepSecondsRemaining <= 0) state.prepSecondsRemaining = getDefaultPrepSeconds();
    $("prepStartBtn").textContent = "Pause Prep";
    state.prepInterval = setInterval(() => {
      state.prepSecondsRemaining = Math.max(0, state.prepSecondsRemaining - 1);
      renderPrepTimer();
      if (state.prepSecondsRemaining <= 0) stopPrepTimer();
    }, 1000);
  }

  function renderPrepTimer() {
    const m = String(Math.floor(state.prepSecondsRemaining / 60)).padStart(2, "0");
    const s = String(state.prepSecondsRemaining % 60).padStart(2, "0");
    $("prepTimerDisplay").textContent = `${m}:${s}`;
  }

  // ==================== MICROPHONE RECORDING ====================
  function pickSupportedMimeType() {
    const candidates = [
      "audio/webm;codecs=opus",
      "audio/webm",
      "audio/mp4",
      "audio/ogg;codecs=opus",
      "audio/ogg",
    ];
    if (typeof MediaRecorder === "undefined") return "";
    for (const mime of candidates) {
      if (MediaRecorder.isTypeSupported(mime)) return mime;
    }
    return "";
  }

  async function startRecording() {
    hideError();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      showError(
        "Microphone Recording Unavailable",
        "Your browser does not expose navigator.mediaDevices.getUserMedia on this origin.",
        "Open the app at http://127.0.0.1:8000 or http://localhost:8000, or use the 'Upload Audio' button."
      );
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      state.mediaStream = stream;
      state.recChunks = [];

      const mimeType = pickSupportedMimeType();
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      state.mediaRecorder = recorder;

      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) state.recChunks.push(ev.data);
      };

      recorder.onstop = () => {
        const finalType = recorder.mimeType || mimeType || "audio/webm";
        const blob = new Blob(state.recChunks, { type: finalType });
        const durationSec = Number(((performance.now() - state.recStartMs) / 1000).toFixed(2));
        const ext = finalType.includes("mp4") ? "m4a" : finalType.includes("ogg") ? "ogg" : "webm";
        setAudioClip(blob, `speech_${Date.now()}.${ext}`, durationSec, "Microphone Recording");
        cleanupMicResources();
      };

      setupMicMeter(stream);
      state.recStartMs = performance.now();
      recorder.start(250);

      $("recDot").classList.add("recording");
      $("startRecBtn").disabled = true;
      $("stopRecBtn").disabled = false;
      $("analyzeBtn").disabled = true;

      state.recTimerInterval = setInterval(() => {
        const sec = (performance.now() - state.recStartMs) / 1000;
        $("speechTimerDisplay").textContent = formatDuration(sec);
      }, 100);
    } catch (err) {
      showError(
        "Microphone Access Denied",
        err.message || "Could not access microphone.",
        "Grant microphone permissions in your browser settings for localhost, or upload an existing audio file."
      );
    }
  }

  function stopRecording() {
    if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") state.mediaRecorder.stop();
    if (state.recTimerInterval) {
      clearInterval(state.recTimerInterval);
      state.recTimerInterval = null;
    }
    $("recDot").classList.remove("recording");
    $("startRecBtn").disabled = false;
    $("stopRecBtn").disabled = true;
  }

  function setupMicMeter(stream) {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtx();
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 512;
      source.connect(analyser);

      state.audioContext = ctx;
      state.analyser = analyser;

      const data = new Uint8Array(analyser.frequencyBinCount);
      const tick = () => {
        if (!state.analyser) return;
        state.analyser.getByteTimeDomainData(data);
        let sumSq = 0;
        for (let i = 0; i < data.length; i++) {
          const norm = (data[i] - 128) / 128;
          sumSq += norm * norm;
        }
        const rms = Math.sqrt(sumSq / data.length);
        $("micMeterFill").style.width = `${Math.min(100, Math.round(rms * 280))}%`;
        state.meterRaf = requestAnimationFrame(tick);
      };
      tick();
    } catch {
      // ignore
    }
  }

  function cleanupMicResources() {
    if (state.meterRaf) {
      cancelAnimationFrame(state.meterRaf);
      state.meterRaf = null;
    }
    $("micMeterFill").style.width = "0%";
    if (state.audioContext) {
      state.audioContext.close().catch(() => {});
      state.audioContext = null;
      state.analyser = null;
    }
    if (state.mediaStream) {
      state.mediaStream.getTracks().forEach((t) => t.stop());
      state.mediaStream = null;
    }
  }

  function handleAudioUpload(ev) {
    hideError();
    const file = ev.target.files && ev.target.files[0];
    if (!file) return;
    setAudioClip(file, file.name, null, "Uploaded File");
    ev.target.value = "";
  }

  function setAudioClip(blob, filename, durationSec, sourceLabel) {
    if (state.audioObjectUrl) URL.revokeObjectURL(state.audioObjectUrl);
    state.audioBlob = blob;
    state.audioFilename = filename;
    state.audioDurationSec = durationSec;
    state.audioObjectUrl = URL.createObjectURL(blob);
    state.pendingIdempotencyKey = `web_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;

    const player = $("audioPlayback");
    player.src = state.audioObjectUrl;
    player.onloadedmetadata = () => {
      if (Number.isFinite(player.duration) && player.duration > 0) {
        state.audioDurationSec = Number(player.duration.toFixed(2));
        updateAudioMetaText(sourceLabel);
      }
    };

    updateAudioMetaText(sourceLabel);
    $("audioPreviewBox").classList.remove("hidden");
    $("analyzeBtn").disabled = false;
  }

  function updateAudioMetaText(sourceLabel) {
    const sizeKb = state.audioBlob ? (state.audioBlob.size / 1024).toFixed(1) : "0";
    const dur = state.audioDurationSec != null ? `${state.audioDurationSec.toFixed(1)}s` : "detecting…";
    const mime = (state.audioBlob && state.audioBlob.type) || "audio";
    $("audioMetaText").textContent = `${sourceLabel} • ${state.audioFilename} • ${mime} • ${sizeKb} KB • ${dur}`;
  }

  function clearAudioClip() {
    if (state.audioObjectUrl) URL.revokeObjectURL(state.audioObjectUrl);
    state.audioBlob = null;
    state.audioFilename = null;
    state.audioDurationSec = null;
    state.audioObjectUrl = null;
    state.pendingIdempotencyKey = null;
    $("audioPlayback").removeAttribute("src");
    $("audioPreviewBox").classList.add("hidden");
    $("speechTimerDisplay").textContent = "00:00.0";
    $("analyzeBtn").disabled = true;
  }

  // ==================== EVALUATION ====================
  function setLoading(isLoading, titleText = "Evaluating native audio with GPT-6.3 Astra…") {
    $("loadingBox").classList.toggle("hidden", !isLoading);
    $("loadingTitle").textContent = titleText;
    $("analyzeBtn").disabled = isLoading || !state.audioBlob;
    const canReEval = Boolean(state.currentRecording && !state.currentRecording.audio_deleted);
    $("reEvaluateBtn").disabled = isLoading || !canReEval;
    $("resReEvaluateBtn").disabled = isLoading || !canReEval;

    if (state.loadingInterval) {
      clearInterval(state.loadingInterval);
      state.loadingInterval = null;
    }
    if (isLoading) {
      const start = Date.now();
      $("loadingElapsed").textContent = "0s";
      state.loadingInterval = setInterval(() => {
        $("loadingElapsed").textContent = `${Math.floor((Date.now() - start) / 1000)}s`;
      }, 500);
    }
  }

  function showError(title, message, resolution = "", rawDetail = "") {
    $("errorTitle").textContent = title;
    $("errorMessage").textContent = message;
    $("errorResolution").textContent = resolution;
    $("errorResolution").classList.toggle("hidden", !resolution);
    if (rawDetail) {
      $("errorRawDetail").textContent = rawDetail;
      $("errorRawWrap").classList.remove("hidden");
    } else {
      $("errorRawWrap").classList.add("hidden");
    }
    $("errorBox").classList.remove("hidden");
  }

  function hideError() {
    $("errorBox").classList.add("hidden");
  }

  async function analyzeNewSpeech() {
    if (!state.audioBlob) return;
    hideError();

    const sit = state.catalog && (state.catalog.situations || []).find((s) => s.id === state.selectedSituationId);
    const mis = state.catalog && (state.catalog.speech_missions || []).find((m) => m.id === state.selectedMissionId);

    const form = new FormData();
    form.append("audio", state.audioBlob, state.audioFilename || "speech.webm");
    form.append("category_id", "motivational_speaking");
    form.append("scenario_id", state.selectedScenarioId);
    form.append("scenario_title", $("scenarioTitleInput").value.trim() || "Motivational Speech");
    form.append("scenario_category", "Motivational Speaking");
    form.append("speech_mode", state.speechMode);
    form.append("difficulty", state.difficulty);
    form.append("audience_description", $("audienceDescInput").value.trim() || "General audience");
    form.append("crowd_size", String(Math.max(1, parseInt($("crowdSizeInput").value, 10) || 100)));
    form.append("delivery_expectations", $("deliveryExpInput").value.trim());
    form.append("evaluation_criteria", $("evalCriteriaInput").value.trim());
    form.append("emotional_or_comedic_target", $("emotionalTargetInput").value.trim());
    form.append("objectives_json", JSON.stringify(state.objectives));
    form.append("twists_json", JSON.stringify(state.twists));
    if (sit) form.append("situation_json", JSON.stringify(sit));
    if (mis) form.append("speech_mission_json", JSON.stringify(mis));
    if (state.activeWeights) form.append("scoring_weights_json", JSON.stringify(state.activeWeights));
    if (state.activeRubricVersion) form.append("rubric_version", state.activeRubricVersion);
    form.append("participant_id", $("participantIdInput").value.trim());
    form.append("delivery_style_label", $("deliveryStyleInput").value.trim());
    if (state.activeLock) form.append("benchmark_lock_id", state.activeLock.id);
    form.append("reasoning_effort", $("reasoningEffortSelect").value);
    if (state.audioDurationSec != null) form.append("duration_seconds", String(state.audioDurationSec));
    if (state.pendingIdempotencyKey) form.append("idempotency_key", state.pendingIdempotencyKey);

    setLoading(true);
    try {
      const res = await fetch("/api/evaluate", { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) {
        showError(
          `Evaluation Failed (${res.status})`,
          data.message || data.detail || "Unknown API error",
          data.resolution || "",
          typeof data.detail === "string" ? data.detail : JSON.stringify(data, null, 2)
        );
        return;
      }
      state.currentRecording = data.recording;
      state.currentEvaluation = data.evaluation;
      renderEvaluationResults(data.recording, data.evaluation);
    } catch (err) {
      showError("Network Error", err.message || "Failed to reach local backend.", "Ensure the FastAPI server is running.");
    } finally {
      setLoading(false);
    }
  }

  async function reEvaluateCurrent() {
    if (!state.currentRecording) return;
    hideError();
    const effort = $("reasoningEffortSelect").value;
    setLoading(true, `Re-evaluating ${state.currentRecording.id} with reasoning='${effort}'…`);
    try {
      const res = await fetch(`/api/recordings/${encodeURIComponent(state.currentRecording.id)}/re-evaluate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reasoning_effort: effort }),
      });
      const data = await res.json();
      if (!res.ok) {
        showError(
          `Re-evaluation Failed (${res.status})`,
          data.message || data.detail || "Unknown error",
          data.resolution || "",
          typeof data.detail === "string" ? data.detail : JSON.stringify(data, null, 2)
        );
        return;
      }
      state.currentRecording = data.recording;
      state.currentEvaluation = data.evaluation;
      renderEvaluationResults(data.recording, data.evaluation);
    } catch (err) {
      showError("Network Error", err.message || "Failed to reach backend.");
    } finally {
      setLoading(false);
    }
  }

  // ==================== RENDER RESULTS ====================
  function renderEvaluationResults(recording, evaluation) {
    const ai = evaluation.ai_response;
    const sb = evaluation.score_breakdown;

    $("resultsSection").classList.remove("hidden");
    const catMeta = [
      recording.category_id,
      recording.rubric_version,
      recording.participant_id ? `Participant: ${recording.participant_id}` : null,
      recording.delivery_style_label ? `Style: ${recording.delivery_style_label}` : null,
      recording.benchmark_lock_id ? `🔒 ${recording.benchmark_lock_id}` : null,
    ].filter(Boolean).join(" • ");
    $("resCategorySubtitle").textContent = catMeta || "Evaluation Report";
    $("resScenarioTitle").textContent = `${recording.scenario_title} (${recording.difficulty} • ${recording.speech_mode})`;
    $("resFinalScore").textContent = Number(evaluation.final_score).toFixed(1);
    $("resGrade").textContent = evaluation.grade;
    $("resReEvaluateBtn").disabled = Boolean(recording.audio_deleted);
    $("resDeleteRecordingBtn").disabled = Boolean(recording.audio_deleted);

    const wp = $("resWeightBreakdown");
    wp.innerHTML = "";
    Object.entries(sb.weights || {}).forEach(([k, w]) => {
      const el = document.createElement("span");
      el.className = "weight-pill";
      const contrib = sb.weighted_contributions ? sb.weighted_contributions[k] : "";
      el.textContent = `${WEIGHT_LABELS[k] || k}: ${Math.round(w * 100)}% (+${contrib})`;
      wp.appendChild(el);
    });

    const aq = ai.audio_quality_and_confidence;
    $("resConfidenceBadge").textContent = `${aq.evaluation_confidence.toUpperCase()} CONFIDENCE`;
    $("resAudioQuality").textContent = aq.audio_quality;
    $("resConfidenceScore").textContent = `${aq.confidence_score}/100`;
    $("resConfidenceNotes").textContent = aq.notes_and_uncertainties;

    const dimGrid = $("resDimensionsGrid");
    dimGrid.innerHTML = "";
    const dims = [
      { title: "Audience Relevance", score: ai.audience_relevance.score, rationale: ai.audience_relevance.rationale },
      {
        title: "Objective Completion",
        score: ai.objective_completion.overall_score,
        rationale: `${ai.objective_completion.objectives.filter((o) => o.completed).length} of ${ai.objective_completion.objectives.length} objectives completed.`,
      },
      { title: "Structure & Clarity", score: ai.structure_and_clarity.score, rationale: ai.structure_and_clarity.rationale },
      { title: "Storytelling & Rhetoric", score: ai.storytelling_and_rhetoric.score, rationale: ai.storytelling_and_rhetoric.rationale },
      {
        title: "Vocal Delivery",
        score: ai.vocal_delivery.score,
        rationale: ai.vocal_delivery.rationale,
        extra: ai.vocal_delivery.audible_observations,
      },
      {
        title: "Emotional / Comedic Impact",
        score: ai.emotional_or_comedic_effectiveness.score,
        rationale: ai.emotional_or_comedic_effectiveness.rationale,
      },
    ];
    dims.forEach((d) => {
      const card = document.createElement("div");
      card.className = "dim-card";
      card.innerHTML = `
        <div class="dim-head">
          <span class="dim-name">${escapeHtml(d.title)}</span>
          <span class="dim-score">${d.score}</span>
        </div>
        <div class="bar-track"><div class="bar-fill" style="width:${clamp(d.score)}%"></div></div>
        <p class="dim-rationale">${escapeHtml(d.rationale)}</p>
        ${d.extra ? `<p class="dim-subnote"><strong>Audible cues:</strong> ${escapeHtml(d.extra)}</p>` : ""}
      `;
      dimGrid.appendChild(card);
    });

    $("resObjectiveOverallScore").textContent = `Overall: ${ai.objective_completion.overall_score}/100`;
    const objList = $("resObjectivesList");
    objList.innerHTML = "";
    if (!ai.objective_completion.objectives.length) {
      objList.innerHTML = `<p class="hint">No specific objectives were assigned for this run.</p>`;
    } else {
      ai.objective_completion.objectives.forEach((o) => {
        const div = document.createElement("div");
        div.className = "obj-eval-item";
        div.innerHTML = `
          <div class="obj-eval-top">
            <strong>${escapeHtml(o.objective)}</strong>
            <div>
              ${o.timestamp ? `<span class="ts-pill">${escapeHtml(o.timestamp)}</span> ` : ""}
              <span class="obj-status-pill ${o.completed ? "done" : "missed"}">${o.completed ? "ACHIEVED" : "MISSED"} • ${o.score}/100</span>
            </div>
          </div>
          <p class="dim-rationale">${escapeHtml(o.supporting_evidence)}</p>
        `;
        objList.appendChild(div);
      });
    }

    // Creative Twists Evaluation
    const twistEvals = ai.twist_evaluations || [];
    const twistSec = $("resTwistsSection");
    if (twistEvals.length) {
      twistSec.classList.remove("hidden");
      const ts = sb.twist_summary || {};
      $("resTwistSummaryChip").textContent =
        `${ts.completed_twists ?? twistEvals.filter((t) => t.completed).length}/${twistEvals.length} completed` +
        (ts.average_twist_score != null ? ` • Avg ${ts.average_twist_score}/100` : "");
      const tList = $("resTwistsList");
      tList.innerHTML = "";
      twistEvals.forEach((tw) => {
        const div = document.createElement("div");
        div.className = "obj-eval-item";
        div.innerHTML = `
          <div class="obj-eval-top">
            <div>
              <span class="badge">${escapeHtml(tw.twist_category)}</span>
              <strong> ${escapeHtml(tw.twist_text)}</strong>
            </div>
            <div>
              ${tw.timestamp ? `<span class="ts-pill">${escapeHtml(tw.timestamp)}</span> ` : ""}
              <span class="obj-status-pill ${tw.completed ? "done" : "missed"}">
                ${tw.completed ? "HIT" : "MISSED"} • Twist ${tw.twist_score}/100 (Integration ${tw.integration_quality_score}/100)
              </span>
            </div>
          </div>
          <p class="dim-rationale">${escapeHtml(tw.supporting_evidence)}</p>
        `;
        tList.appendChild(div);
      });
    } else {
      twistSec.classList.add("hidden");
    }

    const aud = ai.audience_simulation;
    const audGrid = $("resAudienceMeters");
    audGrid.innerHTML = "";
    const audMetrics = [
      { label: "Engagement", val: aud.estimated_engagement, cls: "purple" },
      { label: "Approval", val: aud.estimated_approval, cls: "purple" },
      { label: "Boredom", val: aud.estimated_boredom, cls: "red" },
      { label: "Amusement", val: aud.estimated_amusement, cls: "purple" },
      { label: "Emotional Conn.", val: aud.estimated_emotional_connection, cls: "purple" },
    ];
    audMetrics.forEach((m) => {
      const box = document.createElement("div");
      box.className = "aud-meter";
      box.innerHTML = `
        <span class="label-caps">${escapeHtml(m.label)}</span>
        <div class="aud-meter-val">${m.val}</div>
        <div class="bar-track"><div class="bar-fill ${m.cls}" style="width:${clamp(m.val)}%"></div></div>
      `;
      audGrid.appendChild(box);
    });
    $("resPredictedReaction").textContent = aud.predicted_audience_reaction;
    $("resAudienceFitNotes").textContent = aud.audience_fit_notes;

    renderListItems("resStrengthsList", ai.strengths);
    renderListItems("resImprovementsList", ai.improvements);

    const tl = $("resTimelineList");
    tl.innerHTML = "";
    if (!ai.timestamped_examples.length) {
      tl.innerHTML = `<p class="hint">No timestamped moments reported for this clip.</p>`;
    } else {
      ai.timestamped_examples.forEach((ex) => {
        const item = document.createElement("div");
        item.className = "timeline-item";
        item.innerHTML = `
          <span class="ts-pill">${escapeHtml(ex.timestamp)}</span>
          <span class="badge">${escapeHtml(ex.category)}</span>
          <span>${escapeHtml(ex.observation)}</span>
        `;
        tl.appendChild(item);
      });
    }

    renderApiDiagnostics(recording, evaluation);

    const durStr = evaluation.audio_duration_seconds != null ? `${Number(evaluation.audio_duration_seconds).toFixed(1)}s` : "n/a";
    const shaShort = (evaluation.audio_sha256 || recording.audio_sha256 || "").slice(0, 12);
    $("resTelemetryBar").innerHTML = `
      <span>Recording: ${escapeHtml(evaluation.recording_id)}</span>
      <span>Eval: ${escapeHtml(evaluation.id)}</span>
      ${shaShort ? `<span title="${escapeHtml(evaluation.audio_sha256 || recording.audio_sha256)}">SHA-256: ${escapeHtml(shaShort)}…</span>` : ""}
      ${evaluation.prompt_hash ? `<span>Prompt#: ${escapeHtml(evaluation.prompt_hash)}</span>` : ""}
      <span>Rubric: ${escapeHtml(evaluation.rubric_version)}</span>
      <span>Duration: ${durStr}</span>
      <span>Latency: ${(evaluation.latency_ms / 1000).toFixed(2)}s</span>
      <span>Est. Cost: $${Number(evaluation.estimated_cost_usd || 0).toFixed(5)}</span>
      <span>Time: ${new Date(evaluation.created_at).toLocaleString()}</span>
    `;

    $("resultsSection").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function renderApiDiagnostics(recording, evaluation) {
    const diag = evaluation.api_diagnostics || null;
    const u = (diag && diag.usage) || evaluation.usage || {};
    const badge = $("diagAudioModeBadge");

    if (diag && diag.submitted_raw_audio === true) {
      badge.textContent = "NATIVE RAW AUDIO • NO TRANSCRIPTION";
      badge.className = "badge badge-good";
    } else if (diag && diag.submitted_raw_audio === false) {
      badge.textContent = "NON-NATIVE / TEXT INPUT";
      badge.className = "badge badge-warn";
    } else {
      badge.textContent = "LEGACY RECORD (NO PAYLOAD TRACE)";
      badge.className = "badge";
    }

    const requestedModel = (diag && diag.requested_model) || "Not recorded";
    const returnedModel = (diag && diag.returned_model) || evaluation.model || "Not reported";
    const submissionMode = (diag && diag.submission_mode) || "Not recorded";
    const contentTypes =
      diag && Array.isArray(diag.input_content_types) && diag.input_content_types.length
        ? `Payload items: [${diag.input_content_types.join(", ")}] • store=${String(diag.store_remotely)}`
        : "Payload trace unavailable for this historical run";

    const mime = (diag && diag.audio_mime_type) || recording.mime_type || "Unknown";
    const durStr =
      evaluation.audio_duration_seconds != null
        ? `${Number(evaluation.audio_duration_seconds).toFixed(2)}s`
        : recording.duration_seconds != null
          ? `${Number(recording.duration_seconds).toFixed(2)}s`
          : "Not detected";
    const sizeBytes = (diag && diag.audio_size_bytes) || recording.file_size_bytes;
    const sizeStr = sizeBytes != null ? `${(sizeBytes / 1024).toFixed(1)} KB` : "Unknown size";

    const inputTokens = u.input_tokens != null ? u.input_tokens.toLocaleString() : "0";
    const audioTokensSub =
      u.audio_input_tokens != null
        ? `Audio tokens: ${u.audio_input_tokens.toLocaleString()} • Cached: ${(u.cached_input_tokens || 0).toLocaleString()}`
        : `Audio tokens: not separately itemized by API • Cached: ${(u.cached_input_tokens || 0).toLocaleString()}`;

    const outputTokens = u.output_tokens != null ? u.output_tokens.toLocaleString() : "0";
    const reasoningTokens = u.reasoning_tokens != null ? u.reasoning_tokens.toLocaleString() : "0";
    const totalTokens = u.total_tokens != null ? u.total_tokens.toLocaleString() : "0";

    const costUsd =
      diag && diag.estimated_cost_usd != null
        ? Number(diag.estimated_cost_usd)
        : Number(evaluation.estimated_cost_usd || 0);
    const cb = (diag && diag.cost_breakdown) || evaluation.cost_breakdown || {};
    const costSub =
      cb.input_cost_usd != null
        ? `In: $${Number(cb.input_cost_usd).toFixed(5)} • Cached: $${Number(cb.cached_input_cost_usd || 0).toFixed(5)} • Out: $${Number(cb.output_cost_usd || 0).toFixed(5)}`
        : "";

    const latencyMs = (diag && diag.latency_ms != null ? diag.latency_ms : evaluation.latency_ms) || 0;
    const responseId = (diag && diag.response_id) || "Not reported";
    const responseStatus = (diag && diag.response_status) || "";

    const items = [
      { label: "Requested Model", value: requestedModel, sub: `Reasoning effort: ${evaluation.reasoning_effort}` },
      { label: "Returned Model", value: returnedModel, sub: responseStatus ? `Status: ${responseStatus}` : "" },
      { label: "Audio Submission", value: submissionMode, sub: contentTypes },
      { label: "Audio Duration & Format", value: `${durStr} • ${mime}`, sub: `Raw audio size: ${sizeStr}` },
      { label: "Input Tokens", value: inputTokens, sub: audioTokensSub },
      {
        label: "Output & Reasoning Tokens",
        value: `${outputTokens} out (${reasoningTokens} reasoning)`,
        sub: `Total tokens: ${totalTokens}`,
      },
      { label: "Estimated Total API Cost", value: `$${costUsd.toFixed(6)}`, sub: costSub },
      {
        label: "Response Latency",
        value: `${latencyMs.toLocaleString()} ms`,
        sub: `${(latencyMs / 1000).toFixed(2)} seconds`,
      },
      { label: "API Response ID", value: responseId, sub: `Eval ID: ${evaluation.id}` },
    ];

    const grid = $("resApiDiagnosticsGrid");
    grid.innerHTML = "";
    items.forEach((it) => {
      const card = document.createElement("div");
      card.className = "diag-item";
      card.innerHTML = `
        <span class="label-caps">${escapeHtml(it.label)}</span>
        <div class="diag-value">${escapeHtml(it.value)}</div>
        ${it.sub ? `<div class="diag-sub">${escapeHtml(it.sub)}</div>` : ""}
      `;
      grid.appendChild(card);
    });
  }

  function renderListItems(elId, items) {
    const el = $(elId);
    el.innerHTML = "";
    (items || []).forEach((txt) => {
      const li = document.createElement("li");
      li.textContent = txt;
      el.appendChild(li);
    });
  }

  // ==================== BENCHMARK & ANALYTICS ====================
  async function loadRecordingsList() {
    const params = new URLSearchParams();
    const catF = $("bmFilterCategory").value;
    const lockF = $("bmFilterLock").value;
    if (catF) params.set("category_id", catF);
    if (lockF) params.set("benchmark_lock_id", lockF);

    const qs = params.toString() ? `?${params.toString()}` : "";
    const res = await fetch(`/api/recordings${qs}`);
    const data = await res.json();
    state.recordings = data.recordings || [];

    const container = $("recordingsList");
    container.innerHTML = "";
    if (!state.recordings.length) {
      container.innerHTML = `<p class="hint">No saved recordings match this filter.</p>`;
      return;
    }

    state.recordings.forEach((rec) => {
      const card = document.createElement("div");
      card.className = "rec-card" + (rec.id === state.selectedBenchmarkId ? " selected" : "");
      const avg = rec.avg_score != null ? `AI avg ${rec.avg_score}` : "No runs";
      const hum = rec.human_score != null ? `Human ${rec.human_score}` : "Unrated";
      const part = rec.participant_id ? `👤 ${rec.participant_id}` : "Anon";
      const style = rec.delivery_style_label ? ` • ${rec.delivery_style_label}` : "";
      const delBadge = rec.audio_deleted ? ` • [Audio Deleted]` : "";
      card.innerHTML = `
        <div class="rec-card-title">${escapeHtml(rec.scenario_title)}</div>
        <div class="rec-card-meta">
          <span>${escapeHtml(part)}${escapeHtml(style)}</span>
          <span>${rec.eval_count} run(s)</span>
        </div>
        <div class="rec-card-meta">
          <span>${escapeHtml(rec.rubric_version)}${escapeHtml(delBadge)}</span>
          <span>${avg} • ${hum}</span>
        </div>
      `;
      card.addEventListener("click", () => selectBenchmarkRecording(rec.id));
      container.appendChild(card);
    });
  }

  async function selectBenchmarkRecording(recordingId) {
    state.selectedBenchmarkId = recordingId;
    await loadRecordingsList();

    const res = await fetch(`/api/recordings/${encodeURIComponent(recordingId)}`);
    if (!res.ok) return;
    const data = await res.json();
    renderBenchmarkDetail(data.recording, data.evaluations, data.stats);
  }

  function renderBenchmarkDetail(rec, evaluations, stats) {
    $("benchmarkEmptyState").classList.add("hidden");
    $("benchmarkDetail").classList.remove("hidden");
    $("bmErrorBox").classList.add("hidden");

    $("bmScenarioTitle").textContent = rec.scenario_title;
    const dur = rec.duration_seconds != null ? `${Number(rec.duration_seconds).toFixed(1)}s` : "n/a";
    $("bmMetaSubtitle").textContent =
      `${rec.id} • ${rec.category_id} • ${rec.difficulty} • ${rec.speech_mode} • Crowd: ${rec.crowd_size} • Duration: ${dur}`;

    const pills = $("bmIdentityPills");
    pills.innerHTML = "";
    const pillData = [
      `Rubric: ${rec.rubric_version}`,
      rec.benchmark_lock_id ? `🔒 Lock: ${rec.benchmark_lock_id}` : "Unlocked",
      rec.participant_id ? `Participant: ${rec.participant_id}` : "Participant: unset",
      rec.delivery_style_label ? `Style: ${rec.delivery_style_label}` : "Style: unset",
      rec.audio_sha256 ? `SHA-256: ${rec.audio_sha256.slice(0, 14)}…` : "SHA-256: legacy",
      rec.prompt_hash ? `Prompt#: ${rec.prompt_hash}` : null,
      rec.twists && rec.twists.length ? `Twists: ${rec.twists.length}` : null,
    ].filter(Boolean);
    pillData.forEach((txt) => {
      const span = document.createElement("span");
      span.className = "badge";
      span.textContent = txt;
      if (txt.startsWith("SHA-256:") && rec.audio_sha256) span.title = rec.audio_sha256;
      pills.appendChild(span);
    });

    const isDeleted = Boolean(rec.audio_deleted || !rec.audio_exists);
    $("bmAudioRow").classList.toggle("hidden", isDeleted);
    $("bmAudioDeletedNotice").classList.toggle("hidden", !isDeleted);
    $("bmRunControlsCard").classList.toggle("hidden", isDeleted);
    $("bmDeleteBtn").disabled = isDeleted;
    if (!isDeleted) {
      $("bmAudioPlayer").src = `/api/recordings/${encodeURIComponent(rec.id)}/audio`;
    } else {
      $("bmAudioPlayer").removeAttribute("src");
    }

    $("bmParticipantInput").value = rec.participant_id || "";
    $("bmDeliveryStyleInput").value = rec.delivery_style_label || "";
    $("metadataSaveStatus").textContent = "";

    $("humanScoreInput").value = rec.human_score != null ? rec.human_score : "";
    $("humanNotesInput").value = rec.human_notes || "";
    $("humanSaveStatus").textContent = "";

    const fs = stats.final_score || {};
    const lat = stats.latency_ms || {};
    const deltaText =
      stats.ai_minus_human != null ? `${stats.ai_minus_human >= 0 ? "+" : ""}${stats.ai_minus_human}` : "--";
    $("bmSummaryStats").innerHTML = `
      <div class="stat-card"><span class="label-caps">Runs</span><div class="stat-val">${stats.run_count}</div></div>
      <div class="stat-card"><span class="label-caps">Mean Score</span><div class="stat-val">${fs.mean ?? "--"}</div></div>
      <div class="stat-card"><span class="label-caps">Std Dev / Range</span><div class="stat-val">${fs.stddev ?? "--"} / ${fs.range ?? "--"}</div></div>
      <div class="stat-card"><span class="label-caps">AI − Human</span><div class="stat-val">${deltaText}</div></div>
      <div class="stat-card"><span class="label-caps">Min / Max</span><div class="stat-val">${fs.min ?? "--"}–${fs.max ?? "--"}</div></div>
      <div class="stat-card"><span class="label-caps">Mean Latency</span><div class="stat-val">${lat.mean != null ? (lat.mean / 1000).toFixed(2) + "s" : "--"}</div></div>
      <div class="stat-card"><span class="label-caps">Total Est. Cost</span><div class="stat-val">$${Number(stats.total_cost_usd || 0).toFixed(5)}</div></div>
      <div class="stat-card"><span class="label-caps">Human Score</span><div class="stat-val">${stats.human_score ?? "--"}</div></div>
    `;

    const vBody = $("bmVarianceTableBody");
    vBody.innerHTML = "";
    const rows = [
      ["Overall Weighted Score", stats.final_score],
      ["Audience Relevance", stats.dimensions.audience_relevance],
      ["Objective Completion", stats.dimensions.objective_completion],
      ["Structure & Clarity", stats.dimensions.structure_and_clarity],
      ["Storytelling & Rhetoric", stats.dimensions.storytelling_and_rhetoric],
      ["Vocal Delivery", stats.dimensions.vocal_delivery],
      ["Emotional / Comedic Impact", stats.dimensions.emotional_or_comedic_effectiveness],
      ["[Audience] Engagement", stats.audience_simulation.estimated_engagement],
      ["[Audience] Approval", stats.audience_simulation.estimated_approval],
      ["[Audience] Boredom", stats.audience_simulation.estimated_boredom],
      ["[Audience] Amusement", stats.audience_simulation.estimated_amusement],
      ["[Audience] Emotional Conn.", stats.audience_simulation.estimated_emotional_connection],
    ];
    rows.forEach(([label, s]) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${escapeHtml(label)}</td>
        <td>${s.mean ?? "--"}</td>
        <td>${s.min ?? "--"}</td>
        <td>${s.max ?? "--"}</td>
        <td>${s.range ?? "--"}</td>
        <td>${s.stddev ?? "--"}</td>
      `;
      vBody.appendChild(tr);
    });

    const rBody = $("bmRunsTableBody");
    rBody.innerHTML = "";
    evaluations.forEach((ev) => {
      const tr = document.createElement("tr");
      const u = ev.usage || {};
      tr.innerHTML = `
        <td>${new Date(ev.created_at).toLocaleString()}</td>
        <td>${escapeHtml(ev.rubric_version)}</td>
        <td>${escapeHtml(ev.model)}</td>
        <td>${escapeHtml(ev.reasoning_effort)}</td>
        <td><strong>${Number(ev.final_score).toFixed(2)}</strong></td>
        <td>${(ev.latency_ms / 1000).toFixed(2)}s</td>
        <td>${u.total_tokens || 0}</td>
        <td>$${Number(ev.estimated_cost_usd || 0).toFixed(5)}</td>
        <td><button type="button" class="btn btn-ghost btn-xs">Inspect</button></td>
      `;
      tr.querySelector("button").addEventListener("click", () => {
        state.currentRecording = rec;
        state.currentEvaluation = ev;
        switchTab("simulator");
        renderEvaluationResults(rec, ev);
      });
      rBody.appendChild(tr);
    });
  }

  async function runBenchmark() {
    if (!state.selectedBenchmarkId) return;
    const runs = parseInt($("bmRunsSelect").value, 10) || 3;
    const effort = $("bmEffortSelect").value;

    $("bmErrorBox").classList.add("hidden");
    $("bmLoadingBox").classList.remove("hidden");
    $("bmLoadingText").textContent = `Running ${runs} native-audio evaluation(s) with reasoning='${effort}'…`;
    $("bmRunBtn").disabled = true;

    try {
      const res = await fetch(`/api/recordings/${encodeURIComponent(state.selectedBenchmarkId)}/benchmark`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ runs, reasoning_effort: effort }),
      });
      const data = await res.json();
      if (!res.ok) {
        $("bmErrorTitle").textContent = `Benchmark Failed (${res.status})`;
        $("bmErrorMessage").textContent = data.message || data.detail || "Unknown error";
        $("bmErrorResolution").textContent = data.resolution || "";
        $("bmErrorBox").classList.remove("hidden");
        return;
      }
      renderBenchmarkDetail(data.recording, data.evaluations, data.stats);
      await loadRecordingsList();
    } catch (err) {
      $("bmErrorTitle").textContent = "Network Error";
      $("bmErrorMessage").textContent = err.message || "Failed to reach backend.";
      $("bmErrorResolution").textContent = "";
      $("bmErrorBox").classList.remove("hidden");
    } finally {
      $("bmLoadingBox").classList.add("hidden");
      $("bmRunBtn").disabled = false;
    }
  }

  async function saveHumanRating() {
    if (!state.selectedBenchmarkId) return;
    const rawScore = $("humanScoreInput").value.trim();
    const score = rawScore === "" ? null : Number(rawScore);
    const notes = $("humanNotesInput").value.trim() || null;

    if (score !== null && (Number.isNaN(score) || score < 0 || score > 100)) {
      $("humanSaveStatus").textContent = "Score must be between 0 and 100.";
      return;
    }

    const res = await fetch(`/api/recordings/${encodeURIComponent(state.selectedBenchmarkId)}/human-rating`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ human_score: score, human_notes: notes }),
    });
    if (!res.ok) {
      $("humanSaveStatus").textContent = "Failed to save human rating.";
      return;
    }
    $("humanSaveStatus").textContent = "Saved!";
    await selectBenchmarkRecording(state.selectedBenchmarkId);
  }

  async function saveRecordingMetadata() {
    if (!state.selectedBenchmarkId) return;
    const res = await fetch(`/api/recordings/${encodeURIComponent(state.selectedBenchmarkId)}/metadata`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        participant_id: $("bmParticipantInput").value.trim() || null,
        delivery_style_label: $("bmDeliveryStyleInput").value.trim() || null,
      }),
    });
    if (!res.ok) {
      $("metadataSaveStatus").textContent = "Failed to save participant/style labels.";
      return;
    }
    $("metadataSaveStatus").textContent = "Saved!";
    await selectBenchmarkRecording(state.selectedBenchmarkId);
  }

  async function deleteRecordingAudioById(recordingId, fromSimulator) {
    const confirmed = confirm(
      `Permanently delete the local audio file for ${recordingId}?\n\n` +
      `Your evaluation history, scores, variance stats, human ratings, and CSV export records will be PRESERVED.`
    );
    if (!confirmed) return;

    const res = await fetch(`/api/recordings/${encodeURIComponent(recordingId)}?confirm=true`, {
      method: "DELETE",
    });
    if (!res.ok) return;
    const data = await res.json();

    if (state.currentRecording && state.currentRecording.id === recordingId) {
      state.currentRecording = data.recording;
      $("reEvaluateBtn").disabled = true;
      $("resReEvaluateBtn").disabled = true;
      $("resDeleteRecordingBtn").disabled = true;
    }
    if (!fromSimulator && state.selectedBenchmarkId === recordingId) {
      await selectBenchmarkRecording(recordingId);
    }
  }

  // ==================== UTILITIES ====================
  function formatDuration(sec) {
    const mins = Math.floor(sec / 60);
    const rem = sec % 60;
    return `${String(mins).padStart(2, "0")}:${rem.toFixed(1).padStart(4, "0")}`;
  }

  function clamp(v) {
    return Math.max(0, Math.min(100, Number(v) || 0));
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  document.addEventListener("DOMContentLoaded", init);
})();
