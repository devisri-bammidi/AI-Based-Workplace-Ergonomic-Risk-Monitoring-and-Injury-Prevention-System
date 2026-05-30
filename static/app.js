const uploadForm = document.getElementById("uploadForm");
const fileInput = document.getElementById("fileInput");
const workTypeInput = document.getElementById("workTypeInput");
const historyInput = document.getElementById("historyInput");
const departmentInput = document.getElementById("departmentInput");
const hoursInput = document.getElementById("hoursInput");
const shiftStartInput = document.getElementById("shiftStartInput");
const shiftEndInput = document.getElementById("shiftEndInput");
const statusText = document.getElementById("statusText");
const resultCard = document.getElementById("resultCard");
const logForm = document.getElementById("logForm");
const postureTypeInput = document.getElementById("postureTypeInput");
const durationInput = document.getElementById("durationInput");
const logStatus = document.getElementById("logStatus");

const outFile = document.getElementById("outFile");
const outDeclaredWork = document.getElementById("outDeclaredWork");
const outVerifiedWork = document.getElementById("outVerifiedWork");
const outRisk = document.getElementById("outRisk");
const outScore = document.getElementById("outScore");
const outNeckAngle = document.getElementById("outNeckAngle");
const outBackAngle = document.getElementById("outBackAngle");
const outShoulderTilt = document.getElementById("outShoulderTilt");
const outWristExt = document.getElementById("outWristExt");
const outBreakInterval = document.getElementById("outBreakInterval");
const outCheckInterval = document.getElementById("outCheckInterval");
const outTodo = document.getElementById("outTodo");
const outRefPosture = document.getElementById("outRefPosture");
const outRefCategory = document.getElementById("outRefCategory");
const outDeltaNeck = document.getElementById("outDeltaNeck");
const outDeltaBack = document.getElementById("outDeltaBack");
const outDeltaShoulder = document.getElementById("outDeltaShoulder");
const outDeltaWrist = document.getElementById("outDeltaWrist");
const outMistakes = document.getElementById("outMistakes");
const outRecommendations = document.getElementById("outRecommendations");
const employeeSectionNav = document.getElementById("employeeSectionNav");
const intervalInfoStatus = document.getElementById("intervalInfoStatus");
const intervalDate = document.getElementById("intervalDate");
const intervalShift = document.getElementById("intervalShift");
const intervalBreak = document.getElementById("intervalBreak");
const intervalExpected = document.getElementById("intervalExpected");
const intervalCompleted = document.getElementById("intervalCompleted");
const intervalIncomplete = document.getElementById("intervalIncomplete");
const intervalDoList = document.getElementById("intervalDoList");
const intervalDontList = document.getElementById("intervalDontList");
const intervalScheduleBody = document.getElementById("intervalScheduleBody");
const ctxDepartment = document.getElementById("ctxDepartment");
const ctxPosture = document.getElementById("ctxPosture");
const ctxBreakBasis = document.getElementById("ctxBreakBasis");
const ctxCheckBasis = document.getElementById("ctxCheckBasis");
const weeklyRiskLevel = document.getElementById("weeklyRiskLevel");
const weeklyRiskScore = document.getElementById("weeklyRiskScore");
const weeklyTotalMinutes = document.getElementById("weeklyTotalMinutes");
const weeklyTopPosture = document.getElementById("weeklyTopPosture");
const lastBaselineAt = document.getElementById("lastBaselineAt");
const lastBaselineRisk = document.getElementById("lastBaselineRisk");
const guidanceLatestWork = document.getElementById("guidanceLatestWork");
const guidanceLatestRisk = document.getElementById("guidanceLatestRisk");
const guidanceLatestBreak = document.getElementById("guidanceLatestBreak");
const guidanceLatestCheck = document.getElementById("guidanceLatestCheck");
const guidanceLatestAt = document.getElementById("guidanceLatestAt");
const guidanceResultCard = document.getElementById("guidanceResultCard");
const gOutFile = document.getElementById("gOutFile");
const gOutDeclaredWork = document.getElementById("gOutDeclaredWork");
const gOutVerifiedWork = document.getElementById("gOutVerifiedWork");
const gOutRisk = document.getElementById("gOutRisk");
const gOutScore = document.getElementById("gOutScore");
const gOutNeckAngle = document.getElementById("gOutNeckAngle");
const gOutBackAngle = document.getElementById("gOutBackAngle");
const gOutShoulderTilt = document.getElementById("gOutShoulderTilt");
const gOutWristExt = document.getElementById("gOutWristExt");
const gOutBreakInterval = document.getElementById("gOutBreakInterval");
const gOutCheckInterval = document.getElementById("gOutCheckInterval");
const gOutTodo = document.getElementById("gOutTodo");
const gOutRefPosture = document.getElementById("gOutRefPosture");
const gOutRefCategory = document.getElementById("gOutRefCategory");
const gOutDeltaNeck = document.getElementById("gOutDeltaNeck");
const gOutDeltaBack = document.getElementById("gOutDeltaBack");
const gOutDeltaShoulder = document.getElementById("gOutDeltaShoulder");
const gOutDeltaWrist = document.getElementById("gOutDeltaWrist");
const gOutMistakes = document.getElementById("gOutMistakes");
const gOutRecommendations = document.getElementById("gOutRecommendations");
let swRegistration = null;
let effectiveBreakIntervalMinutes = null;

function syncAssessmentToGuidancePanel(hasLatest) {
  if (!guidanceResultCard) return;
  if (!hasLatest) {
    guidanceResultCard.classList.add("hidden");
    return;
  }
  guidanceResultCard.classList.remove("hidden");
  if (gOutFile) {
    gOutFile.textContent = outFile?.textContent || "-";
  }
  gOutDeclaredWork.textContent = outDeclaredWork.textContent || "-";
  gOutVerifiedWork.textContent = outVerifiedWork.textContent || "-";
  gOutRisk.textContent = outRisk.textContent || "-";
  gOutScore.textContent = outScore.textContent || "-";
  gOutNeckAngle.textContent = outNeckAngle.textContent || "-";
  gOutBackAngle.textContent = outBackAngle.textContent || "-";
  gOutShoulderTilt.textContent = outShoulderTilt.textContent || "-";
  gOutWristExt.textContent = outWristExt.textContent || "-";
  gOutBreakInterval.textContent = outBreakInterval.textContent || "-";
  gOutCheckInterval.textContent = outCheckInterval.textContent || "-";
  gOutTodo.textContent = outTodo.textContent || "-";
  gOutRefPosture.textContent = outRefPosture.textContent || "-";
  gOutRefCategory.textContent = outRefCategory.textContent || "-";
  gOutDeltaNeck.textContent = outDeltaNeck.textContent || "-";
  gOutDeltaBack.textContent = outDeltaBack.textContent || "-";
  gOutDeltaShoulder.textContent = outDeltaShoulder.textContent || "-";
  gOutDeltaWrist.textContent = outDeltaWrist.textContent || "-";
  gOutMistakes.innerHTML = outMistakes.innerHTML;
  gOutRecommendations.innerHTML = outRecommendations.innerHTML;
}

async function registerServiceWorker() {
  if (!("serviceWorker" in navigator)) return;
  try {
    swRegistration = await navigator.serviceWorker.register("/static/sw.js");
  } catch (_error) {
    // silent
  }
}

function showBrowserNotification(title, message) {
  if (!("Notification" in window)) return;
  if (Notification.permission === "granted") {
    if (swRegistration && typeof swRegistration.showNotification === "function") {
      swRegistration.showNotification(title, {
        body: message,
        tag: "posture-break-reminder",
        renotify: true,
      });
    } else {
      new Notification(title, { body: message });
    }
    return;
  }
  if (Notification.permission !== "denied") {
    Notification.requestPermission().then((permission) => {
      if (permission === "granted") {
        new Notification(title, { body: message });
      }
    });
  }
}

function scheduleStatusClass(status) {
  if (status === "SENT") return "pill pill-low";
  if (status === "PENDING") return "pill pill-medium";
  if (status === "NOT_LOGGED") return "pill pill-neutral";
  return "pill pill-high";
}

function setupEmployeeTabs() {
  if (!employeeSectionNav) return;
  const links = Array.from(employeeSectionNav.querySelectorAll(".section-nav-link[data-tab-key]"));
  const panes = Array.from(document.querySelectorAll(".tab-pane[data-tab-key]"));
  if (!links.length || !panes.length) return;

  const setActiveTab = (tabKey) => {
    links.forEach((link) => {
      const active = (link.getAttribute("data-tab-key") || "") === tabKey;
      link.classList.toggle("active", active);
    });
    panes.forEach((pane) => {
      const match = (pane.getAttribute("data-tab-key") || "") === tabKey;
      pane.classList.toggle("tab-pane-hidden", !match);
      pane.classList.toggle("in-view", match);
    });
  };

  links.forEach((link) => {
    link.addEventListener("click", (event) => {
      event.preventDefault();
      const tabKey = link.getAttribute("data-tab-key") || "";
      if (!tabKey) return;
      setActiveTab(tabKey);
    });
  });

  setActiveTab("guidance");
}

function renderAssessmentFromLatest(latest, prefs) {
  const hasLatest = Boolean(latest && latest.id);
  const effectiveBreakLabel = effectiveBreakIntervalMinutes
    ? `${effectiveBreakIntervalMinutes} min`
    : null;
  if (guidanceLatestWork) {
    guidanceLatestWork.textContent = hasLatest
      ? (latest.verified_work_type || latest.declared_work_type || prefs?.verified_work_type || "-")
      : "-";
  }
  if (guidanceLatestRisk) {
    guidanceLatestRisk.textContent = hasLatest
      ? `${latest.posture_risk_level || "-"} (${latest.posture_risk_score ?? "-"}%)`
      : "-";
  }
  if (guidanceLatestBreak) {
    guidanceLatestBreak.textContent = effectiveBreakLabel
      || (hasLatest && latest.intervals?.break_interval_minutes
      ? `${latest.intervals.break_interval_minutes} min`
      : "-");
  }
  if (guidanceLatestCheck) {
    guidanceLatestCheck.textContent = hasLatest && latest.intervals?.posture_check_interval_minutes
      ? `${latest.intervals.posture_check_interval_minutes} min`
      : "-";
  }
  if (guidanceLatestAt) {
    guidanceLatestAt.textContent = hasLatest ? (latest.created_at || "-") : "-";
  }
  if (!hasLatest) {
    resultCard.classList.add("hidden");
    if (outFile) {
      outFile.textContent = "-";
    }
    outDeclaredWork.textContent = "-";
    outVerifiedWork.textContent = "-";
    outRisk.textContent = "-";
    outScore.textContent = "-";
    outNeckAngle.textContent = "-";
    outBackAngle.textContent = "-";
    outShoulderTilt.textContent = "-";
    outWristExt.textContent = "-";
    outBreakInterval.textContent = "-";
    outCheckInterval.textContent = "-";
    outTodo.textContent = "-";
    outRefPosture.textContent = "-";
    outRefCategory.textContent = "-";
    outDeltaNeck.textContent = "-";
    outDeltaBack.textContent = "-";
    outDeltaShoulder.textContent = "-";
    outDeltaWrist.textContent = "-";
    outMistakes.innerHTML = "";
    outRecommendations.innerHTML = "";
    syncAssessmentToGuidancePanel(false);
    return;
  }
  resultCard.classList.remove("hidden");
  if (outFile) {
    outFile.textContent = latest.baseline_image_name || "-";
  }
  outDeclaredWork.textContent = latest.declared_work_type || prefs?.declared_work_type || "-";
  outVerifiedWork.textContent = latest.verified_work_type || prefs?.verified_work_type || "-";
  outRisk.textContent = latest.posture_risk_level || "-";
  outScore.textContent = latest.posture_risk_score !== undefined ? `${latest.posture_risk_score}%` : "-";
  const angles = latest.posture_angles || {};
  outNeckAngle.textContent = `${angles.neck_angle ?? "-"} deg`;
  outBackAngle.textContent = `${angles.back_angle ?? "-"} deg`;
  outShoulderTilt.textContent = `${angles.shoulder_tilt ?? "-"} deg`;
  outWristExt.textContent = `${angles.wrist_extension ?? "-"} deg`;
  outBreakInterval.textContent = effectiveBreakLabel
    || (latest.intervals?.break_interval_minutes
      ? `${latest.intervals.break_interval_minutes} min`
      : (prefs?.break_interval_minutes ? `${prefs.break_interval_minutes} min` : "-"));
  outCheckInterval.textContent = latest.intervals?.posture_check_interval_minutes
    ? `${latest.intervals.posture_check_interval_minutes} min`
    : (prefs?.posture_check_interval_minutes ? `${prefs.posture_check_interval_minutes} min` : "-");
  outTodo.textContent = latest.is_work_type_match
    ? "Work type verified. Follow intervals and posture guidance."
    : "Work type mismatch found. Please validate selected work type.";
  if (latest.reference_comparison) {
    const ref = latest.reference_comparison || {};
    outRefPosture.textContent = ref.matched_reference_posture || "-";
    outRefCategory.textContent = ref.matched_category || "-";
    outDeltaNeck.textContent = `${ref.angle_deltas?.neck ?? "-"} deg`;
    outDeltaBack.textContent = `${ref.angle_deltas?.back ?? "-"} deg`;
    outDeltaShoulder.textContent = `${ref.angle_deltas?.shoulder_tilt ?? "-"} deg`;
    outDeltaWrist.textContent = `${ref.angle_deltas?.wrist_extension ?? "-"} deg`;
  } else {
    outRefPosture.textContent = "-";
    outRefCategory.textContent = "-";
    outDeltaNeck.textContent = "-";
    outDeltaBack.textContent = "-";
    outDeltaShoulder.textContent = "-";
    outDeltaWrist.textContent = "-";
  }
  outMistakes.innerHTML = "";
  (latest.mistakes || []).forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    outMistakes.appendChild(li);
  });
  outRecommendations.innerHTML = "";
  (latest.guidance || []).forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    outRecommendations.appendChild(li);
  });
  syncAssessmentToGuidancePanel(true);
}

async function saveShiftSettingsToDb() {
  const shift_start_time = (shiftStartInput?.value || "").trim();
  const shift_end_time = (shiftEndInput?.value || "").trim();
  if (!shift_start_time || !shift_end_time) return;
  try {
    const response = await fetch("/api/employee/shift-settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ shift_start_time, shift_end_time }),
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    await refreshEmployeeDashboardOnce();
  } catch (_error) {
    // silent
  }
}

async function loadWorkTypes() {
  try {
    const response = await fetch("/api/work-types");
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    workTypeInput.innerHTML = "";
    payload.work_types.forEach((workType) => {
      const option = document.createElement("option");
      option.value = workType;
      option.textContent = workType;
      workTypeInput.appendChild(option);
    });
  } catch (_error) {
    // silent
  }
}

async function loadPostureLogOptions() {
  try {
    const response = await fetch("/api/employee/posture-options");
    const payload = await response.json();
    if (!response.ok || !payload.ok || !postureTypeInput) return;
    const values = (payload.posture_options && payload.posture_options.length)
      ? payload.posture_options
      : ["Correct Sitting", "Bent Neck", "Slouched Sitting", "Uneven Shoulders", "Wrist Strain Posture"];
    const current = postureTypeInput.value || "Correct Sitting";
    postureTypeInput.innerHTML = "";
    values.forEach((name) => {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      postureTypeInput.appendChild(option);
    });
    if (Array.from(postureTypeInput.options).some((opt) => opt.value === current)) {
      postureTypeInput.value = current;
    } else if (Array.from(postureTypeInput.options).some((opt) => opt.value === "Correct Sitting")) {
      postureTypeInput.value = "Correct Sitting";
    }
  } catch (_error) {
    // silent
  }
}

async function loadDepartmentOptions() {
  try {
    const response = await fetch("/api/employee/departments");
    const payload = await response.json();
    if (!response.ok || !payload.ok || !departmentInput) return;
    const current = departmentInput.value || "General";
    departmentInput.innerHTML = "";
    (payload.departments || []).forEach((name) => {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      departmentInput.appendChild(option);
    });
    if (Array.from(departmentInput.options).some((opt) => opt.value === current)) {
      departmentInput.value = current;
    } else if (Array.from(departmentInput.options).some((opt) => opt.value === "General")) {
      departmentInput.value = "General";
    }
  } catch (_error) {
    // silent
  }
}

async function checkBreakReminder() {
  try {
    const response = await fetch("/api/employee/break-reminder");
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    if (payload.should_notify) {
      statusText.textContent = payload.message;
      showBrowserNotification("Posture Break Reminder", payload.message);
      loadIntervalInfo();
    }
  } catch (_error) {
    // silent
  }
}

async function loadIntervalInfo() {
  try {
    const response = await fetch("/api/employee/interval-info");
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    effectiveBreakIntervalMinutes = Number(payload.break_interval_minutes) || null;
    const effectiveBreakLabel = effectiveBreakIntervalMinutes
      ? `${effectiveBreakIntervalMinutes} min`
      : "-";

    intervalDate.textContent = payload.date || "-";
    intervalShift.textContent = `${payload.shift?.start || "-"} - ${payload.shift?.end || "-"}`;
    intervalBreak.textContent = effectiveBreakLabel;
    if (ctxDepartment) {
      ctxDepartment.textContent = payload.department || ctxDepartment.textContent || "-";
    }
    if (ctxPosture) {
      ctxPosture.textContent = payload.posture_for_interval || "-";
    }
    if (ctxBreakBasis) {
      const breakBasisSource = payload.break_interval_source_text || "-";
      ctxBreakBasis.textContent = `${effectiveBreakLabel} (${breakBasisSource})`;
    }
    if (ctxCheckBasis) {
      const checkMins = payload.posture_check_interval_minutes ? `${payload.posture_check_interval_minutes} min` : "-";
      const checkSrc = payload.posture_check_source_text || "-";
      ctxCheckBasis.textContent = `${checkMins} (${checkSrc})`;
    }
    outBreakInterval.textContent = effectiveBreakLabel;
    if (gOutBreakInterval) {
      gOutBreakInterval.textContent = effectiveBreakLabel;
    }
    if (guidanceLatestBreak) {
      guidanceLatestBreak.textContent = effectiveBreakLabel;
    }
    intervalExpected.textContent = payload.expected_notifications_today ?? 0;
    intervalCompleted.textContent = payload.completed_notifications_today ?? 0;
    intervalIncomplete.textContent = payload.incomplete_notifications_today ?? 0;

    intervalDoList.innerHTML = "";
    (payload.posture_do || []).forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      intervalDoList.appendChild(li);
    });
    intervalDontList.innerHTML = "";
    (payload.posture_dont || []).forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      intervalDontList.appendChild(li);
    });

    intervalScheduleBody.innerHTML = "";
    (payload.schedule_slots || []).forEach((row) => {
      const tr = document.createElement("tr");
      const left = Number(row.time_left_minutes || 0);
      tr.innerHTML = `
        <td>${row.slot_index || "-"}</td>
        <td>${row.planned_time || "-"}</td>
        <td><span class="${scheduleStatusClass(row.status || "")}">${row.status || "-"}</span></td>
        <td>${left > 0 ? `${left} min` : "-"}</td>
      `;
      intervalScheduleBody.appendChild(tr);
    });
    if (!intervalScheduleBody.children.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="4">No schedule slots for today.</td>`;
      intervalScheduleBody.appendChild(tr);
    }

    intervalInfoStatus.textContent = "Showing today's completion and guidance info.";
  } catch (error) {
    intervalInfoStatus.textContent = `Interval info error: ${error.message}`;
  }
}

async function loadDashboardPlan() {
  try {
    const response = await fetch("/api/employee/dashboard-plan");
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    const shift = payload.shift_settings || {};
    const prefs = payload.preferences || {};
    const weekly = payload.weekly_posture_log || {};
    const weeklyRisk = payload.weekly_risk || {};
    const latest = payload.latest_assessment || null;
    if (ctxDepartment && payload.department) {
      ctxDepartment.textContent = payload.department;
    }
    if (departmentInput && payload.department) {
      if (!Array.from(departmentInput.options).some((opt) => opt.value === payload.department)) {
        const option = document.createElement("option");
        option.value = payload.department;
        option.textContent = payload.department;
        departmentInput.appendChild(option);
      }
      departmentInput.value = payload.department;
    }
    if (shift.shift_start_time) {
      shiftStartInput.value = shift.shift_start_time;
    }
    if (shift.shift_end_time) {
      shiftEndInput.value = shift.shift_end_time;
    }
    if (prefs.history_text !== undefined) {
      historyInput.value = prefs.history_text || "";
    }
    if (prefs.work_hours_per_day !== undefined && prefs.work_hours_per_day !== null) {
      hoursInput.value = String(prefs.work_hours_per_day);
    }
    if (prefs.declared_work_type) {
      workTypeInput.value = prefs.declared_work_type;
    }
    if (weeklyRiskLevel) {
      weeklyRiskLevel.textContent = weeklyRisk.risk_level || "-";
    }
    if (weeklyRiskScore) {
      weeklyRiskScore.textContent = weeklyRisk.risk_score !== undefined ? `${weeklyRisk.risk_score}%` : "-";
    }
    if (weeklyTotalMinutes) {
      weeklyTotalMinutes.textContent = weekly.total_minutes !== undefined ? String(weekly.total_minutes) : "0";
    }
    if (weeklyTopPosture) {
      weeklyTopPosture.textContent = weekly.top_posture || "-";
    }
    if (lastBaselineAt) {
      lastBaselineAt.textContent = latest?.created_at || "-";
    }
    if (lastBaselineRisk) {
      lastBaselineRisk.textContent = latest?.posture_risk_level
        ? `${latest.posture_risk_level} (${latest.posture_risk_score ?? "-"}%)`
        : "-";
    }
    renderAssessmentFromLatest(latest, prefs);
  } catch (_error) {
    // silent
  }
}

async function refreshEmployeeDashboardOnce() {
  await loadDashboardPlan();
  await loadIntervalInfo();
}

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = fileInput.files[0];

  if (!file) {
    statusText.textContent = "Please choose a baseline image first.";
    return;
  }

  const formData = new FormData();
  formData.append("baseline_image", file);
  formData.append("work_type", workTypeInput.value);
  formData.append("department", departmentInput?.value || "General");
  formData.append("history_text", historyInput.value || "");
  formData.append("work_hours_per_day", hoursInput.value || "8");
  formData.append("shift_start_time", shiftStartInput.value || "09:00");
  formData.append("shift_end_time", shiftEndInput.value || "17:00");

  statusText.textContent = "Uploading baseline image and generating posture plan...";

  try {
    const response = await fetch("/api/employee/baseline-assessment", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();

    if (!response.ok || !payload.ok) {
      statusText.textContent = payload.error || "Could not upload the file.";
      return;
    }

    if (outFile) {
      outFile.textContent = payload.baseline_image;
    }
    outDeclaredWork.textContent = payload.declared_work_type;
    outVerifiedWork.textContent = payload.verified_work_type;
    outRisk.textContent = payload.risk_level;
    outScore.textContent = `${payload.risk_score}%`;
    const angles = payload.posture_angles || {};
    outNeckAngle.textContent = `${angles.neck_angle ?? "-"} deg`;
    outBackAngle.textContent = `${angles.back_angle ?? "-"} deg`;
    outShoulderTilt.textContent = `${angles.shoulder_tilt ?? "-"} deg`;
    outWristExt.textContent = `${angles.wrist_extension ?? "-"} deg`;
    outBreakInterval.textContent = `${payload.intervals.break_interval_minutes} min`;
    outCheckInterval.textContent = `${payload.intervals.posture_check_interval_minutes} min`;
    outTodo.textContent = payload.work_type_match
      ? "Work type verified. Follow intervals and posture guidance."
      : "Work type mismatch found. Please validate selected work type.";
    const ref = payload.reference_comparison || null;
    if (ref) {
      outRefPosture.textContent = ref.matched_reference_posture || "-";
      outRefCategory.textContent = ref.matched_category || "-";
      outDeltaNeck.textContent = `${ref.angle_deltas?.neck ?? "-"} deg`;
      outDeltaBack.textContent = `${ref.angle_deltas?.back ?? "-"} deg`;
      outDeltaShoulder.textContent = `${ref.angle_deltas?.shoulder_tilt ?? "-"} deg`;
      outDeltaWrist.textContent = `${ref.angle_deltas?.wrist_extension ?? "-"} deg`;
    } else {
      outRefPosture.textContent = "-";
      outRefCategory.textContent = "-";
      outDeltaNeck.textContent = "-";
      outDeltaBack.textContent = "-";
      outDeltaShoulder.textContent = "-";
      outDeltaWrist.textContent = "-";
    }

    outMistakes.innerHTML = "";
    payload.mistakes.forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      outMistakes.appendChild(li);
    });
    outRecommendations.innerHTML = "";
    payload.guidance.forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      outRecommendations.appendChild(li);
    });

    resultCard.classList.remove("hidden");
    statusText.textContent = "Baseline assessment saved. Dashboard intervals are updated.";
    await refreshEmployeeDashboardOnce();
  } catch (error) {
    statusText.textContent = `Error: ${error.message}`;
  }
});

logForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const durationMinutes = Number.parseInt(durationInput.value, 10);
  if (!durationMinutes || durationMinutes <= 0) {
    logStatus.textContent = "Please enter valid duration minutes.";
    return;
  }
  try {
    const response = await fetch("/api/employee/posture-log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        posture_type: postureTypeInput.value,
        duration_minutes: durationMinutes,
      }),
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      logStatus.textContent = payload.error || "Could not save posture log.";
      return;
    }
    logStatus.textContent = `Saved. Weekly risk: ${payload.weekly_risk.risk_level} (${payload.weekly_risk.risk_score}%).`;
    await refreshEmployeeDashboardOnce();
  } catch (error) {
    logStatus.textContent = `Error: ${error.message}`;
  }
});

async function initEmployeeDashboard() {
  await loadDepartmentOptions();
  await loadWorkTypes();
  await loadPostureLogOptions();
  await refreshEmployeeDashboardOnce();
}

initEmployeeDashboard();
registerServiceWorker();
checkBreakReminder();
setupEmployeeTabs();
shiftStartInput?.addEventListener("change", saveShiftSettingsToDb);
shiftEndInput?.addEventListener("change", saveShiftSettingsToDb);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    checkBreakReminder();
    refreshEmployeeDashboardOnce();
  }
});
window.addEventListener("focus", () => {
  checkBreakReminder();
  refreshEmployeeDashboardOnce();
});
setInterval(checkBreakReminder, 30000);
setInterval(refreshEmployeeDashboardOnce, 20000);
