const kpiTotal = document.getElementById("kpiTotal");
const kpiHigh = document.getElementById("kpiHigh");
const kpiMedium = document.getElementById("kpiMedium");
const kpiTopPosture = document.getElementById("kpiTopPosture");
const recordsBody = document.getElementById("recordsBody");
const enableNotifyBtn = document.getElementById("enableNotifyBtn");
const notifyStatus = document.getElementById("notifyStatus");
const departmentFilter = document.getElementById("departmentFilter");
const employeeSearchInput = document.getElementById("employeeSearchInput");
const employeesBody = document.getElementById("employeesBody");
const workTypeForm = document.getElementById("workTypeForm");
const workTypeStatus = document.getElementById("workTypeStatus");
const hourlyMessagesUploadForm = document.getElementById("hourlyMessagesUploadForm");
const hourlyMessagesUploadStatus = document.getElementById("hourlyMessagesUploadStatus");
const outWtName = document.getElementById("outWtName");
const outWtCategory = document.getElementById("outWtCategory");
const outWtNeck = document.getElementById("outWtNeck");
const outWtBack = document.getElementById("outWtBack");
const outWtShoulder = document.getElementById("outWtShoulder");
const outWtWrist = document.getElementById("outWtWrist");
const employeeDetailsStatus = document.getElementById("employeeDetailsStatus");
const detailUsername = document.getElementById("detailUsername");
const detailDepartment = document.getElementById("detailDepartment");
const detailShift = document.getElementById("detailShift");
const detailLastLogin = document.getElementById("detailLastLogin");
const detailVerifiedWork = document.getElementById("detailVerifiedWork");
const detailWorkHours = document.getElementById("detailWorkHours");
const detailBreakInterval = document.getElementById("detailBreakInterval");
const scheduledLogsBody = document.getElementById("scheduledLogsBody");
const recentPostureLogsBody = document.getElementById("recentPostureLogsBody");
const scheduledPreviewBody = document.getElementById("scheduledPreviewBody");
const detailScheduleExpected = document.getElementById("detailScheduleExpected");
const detailScheduleSent = document.getElementById("detailScheduleSent");
const detailSchedulePending = document.getElementById("detailSchedulePending");
const detailScheduleMissed = document.getElementById("detailScheduleMissed");
const detailScheduleNotLogged = document.getElementById("detailScheduleNotLogged");
const detailScheduleBody = document.getElementById("detailScheduleBody");
const editEmployeeForm = document.getElementById("editEmployeeForm");
const editEmployeeStatus = document.getElementById("editEmployeeStatus");
const editEmployeeSection = document.getElementById("editEmployeeSection");
const openEditBtn = document.getElementById("openEditBtn");
const openAngleImageBtn = document.getElementById("openAngleImageBtn");
const editUsername = document.getElementById("editUsername");
const editDepartment = document.getElementById("editDepartment");
const editDeclaredWork = document.getElementById("editDeclaredWork");
const editVerifiedWork = document.getElementById("editVerifiedWork");
const editHistoryText = document.getElementById("editHistoryText");
const editWorkHours = document.getElementById("editWorkHours");
const editBreakInterval = document.getElementById("editBreakInterval");
const editPostureCheckInterval = document.getElementById("editPostureCheckInterval");
const editShiftStart = document.getElementById("editShiftStart");
const editShiftEnd = document.getElementById("editShiftEnd");
const deptMinutesUploadForm = document.getElementById("deptMinutesUploadForm");
const deptMinutesUploadStatus = document.getElementById("deptMinutesUploadStatus");
const deptMinutesFilter = document.getElementById("deptMinutesFilter");
const refreshDeptMinutesBtn = document.getElementById("refreshDeptMinutesBtn");
const deptMinutesBody = document.getElementById("deptMinutesBody");
const analyticsDepartmentFilter = document.getElementById("analyticsDepartmentFilter");
const analyticsPostureFilter = document.getElementById("analyticsPostureFilter");
const analyticsStatus = document.getElementById("analyticsStatus");
const analyticsTotalMinutes = document.getElementById("analyticsTotalMinutes");
const analyticsRecordCount = document.getElementById("analyticsRecordCount");
const departmentPieGraph = document.getElementById("departmentPieGraph");
const posturePieGraph = document.getElementById("posturePieGraph");
const departmentPieLegend = document.getElementById("departmentPieLegend");
const posturePieLegend = document.getElementById("posturePieLegend");
const riskPieGraph = document.getElementById("riskPieGraph");
const riskPieLegend = document.getElementById("riskPieLegend");
const intervalBarGraph = document.getElementById("intervalBarGraph");
const weeklyRiskStatus = document.getElementById("weeklyRiskStatus");
const weeklyRiskDepartmentFilter = document.getElementById("weeklyRiskDepartmentFilter");
const refreshWeeklyRiskBtn = document.getElementById("refreshWeeklyRiskBtn");
const weeklyEmployeeRiskBody = document.getElementById("weeklyEmployeeRiskBody");
const weeklyDeptRiskBody = document.getElementById("weeklyDeptRiskBody");
const adminSectionNav = document.getElementById("adminSectionNav");
const guidanceRuleForm = document.getElementById("guidanceRuleForm");
const guidanceRuleStatus = document.getElementById("guidanceRuleStatus");
const guidancePostureType = document.getElementById("guidancePostureType");
const guidanceRiskLevel = document.getElementById("guidanceRiskLevel");
const guidancePainKeyword = document.getElementById("guidancePainKeyword");
const guidancePriority = document.getElementById("guidancePriority");
const guidanceDoText = document.getElementById("guidanceDoText");
const guidanceDontText = document.getElementById("guidanceDontText");
const guidanceFilterPosture = document.getElementById("guidanceFilterPosture");
const guidanceFilterRisk = document.getElementById("guidanceFilterRisk");
const guidanceFilterPain = document.getElementById("guidanceFilterPain");
const refreshGuidanceRulesBtn = document.getElementById("refreshGuidanceRulesBtn");
const guidanceRulesBody = document.getElementById("guidanceRulesBody");
const angleImageSection = document.getElementById("angleImageSection");
const angleImageStatus = document.getElementById("angleImageStatus");
const angleImagePreview = document.getElementById("angleImagePreview");

const seenAlerts = new Set();
let selectedEmployee = "";
const PIE_COLORS = [
  "#0b6d88",
  "#f59f3a",
  "#186a46",
  "#b00020",
  "#5a666e",
  "#34699a",
  "#8f6200",
  "#1b9aaa",
  "#a13d63",
  "#4f5d75",
];
const RISK_COLORS = {
  HIGH: "#b00020",
  MEDIUM: "#f59f3a",
  LOW: "#186a46",
};
const DEPARTMENT_COLORS = {
  Engineering: "#0b6d88",
  HR: "#b64e00",
  Finance: "#1c7c54",
  Operations: "#7a3e9d",
  Design: "#34699a",
  QA: "#8f6200",
  Support: "#1b9aaa",
  Sales: "#a13d63",
  Admin: "#4f5d75",
  Data: "#275d38",
  General: "#6b7280",
  Unknown: "#5a666e",
};

function setupSectionNav() {
  if (!adminSectionNav) return;
  const links = Array.from(adminSectionNav.querySelectorAll(".section-nav-link[data-tab-key]"));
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
      adminSectionNav.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  const defaultTab = links[0].getAttribute("data-tab-key") || "worktype";
  setActiveTab(defaultTab);
}

function riskClass(level) {
  if (level === "HIGH") return "pill pill-high";
  if (level === "MEDIUM") return "pill pill-medium";
  return "pill pill-low";
}

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function ensureSelectOption(selectEl, value) {
  if (!selectEl || value === null || value === undefined) return;
  const val = String(value);
  if (!val.trim()) return;
  const exists = Array.from(selectEl.options).some((opt) => opt.value === val);
  if (!exists) {
    const option = document.createElement("option");
    option.value = val;
    option.textContent = val;
    selectEl.appendChild(option);
  }
}

function scheduleStatusClass(level) {
  if (level === "SENT") return "pill pill-low";
  if (level === "PENDING") return "pill pill-medium";
  if (level === "NOT_LOGGED") return "pill pill-neutral";
  return "pill pill-high";
}

async function refreshDashboard() {
  try {
    const response = await fetch("/api/admin/summary");
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      return;
    }

    const data = payload.data;
    kpiTotal.textContent = data.total_records;
    kpiHigh.textContent = data.high_risk_pct_label;
    kpiMedium.textContent = data.medium_risk_pct_label;
    kpiTopPosture.textContent = data.top_posture_issue;

    if (recordsBody) {
      recordsBody.innerHTML = "";
      data.records.forEach((row) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${row.uploaded_at}</td>
          <td>${row.employee_id}</td>
          <td>${row.posture}</td>
          <td><span class="${riskClass(row.risk_level)}">${row.risk_level}</span></td>
          <td>${row.risk_score_label}</td>
          <td>${row.file_name}</td>
        `;
        recordsBody.appendChild(tr);
      });
      if (!recordsBody.children.length) {
        const tr = document.createElement("tr");
        tr.innerHTML = `<td colspan="6">No analysis records found.</td>`;
        recordsBody.appendChild(tr);
      }
    }
  } catch (error) {
    // Keep existing status text; transient polling/network issues should not replace UI status.
    // eslint-disable-next-line no-console
    console.warn("Dashboard refresh failed:", error);
  }
}

async function loadDepartments() {
  try {
    const response = await fetch("/api/admin/departments");
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;

    const current = departmentFilter.value;
    departmentFilter.innerHTML = `<option value="">All Departments</option>`;
    payload.departments.forEach((name) => {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      departmentFilter.appendChild(option);
    });
    departmentFilter.value = current;
    const editCurrent = editDepartment?.value || "";
    if (editDepartment) {
      editDepartment.innerHTML = "";
      payload.departments.forEach((name) => {
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        editDepartment.appendChild(option);
      });
      if (editCurrent && Array.from(editDepartment.options).some((opt) => opt.value === editCurrent)) {
        editDepartment.value = editCurrent;
      } else if (payload.departments.includes("General")) {
        editDepartment.value = "General";
      }
    }
  } catch (_error) {
    // silent
  }
}

async function loadDeptMinutesDepartments() {
  try {
    const response = await fetch("/api/admin/department-posture-departments");
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    const current = deptMinutesFilter.value;
    const currentAnalytics = analyticsDepartmentFilter.value;
    const currentWeekly = weeklyRiskDepartmentFilter?.value || "";
    deptMinutesFilter.innerHTML = `<option value="">All Departments</option>`;
    analyticsDepartmentFilter.innerHTML = `<option value="">All Departments</option>`;
    if (weeklyRiskDepartmentFilter) {
      weeklyRiskDepartmentFilter.innerHTML = `<option value="">All Departments</option>`;
    }
    payload.departments.forEach((name) => {
      const optionA = document.createElement("option");
      optionA.value = name;
      optionA.textContent = name;
      deptMinutesFilter.appendChild(optionA);
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      analyticsDepartmentFilter.appendChild(option);
      if (weeklyRiskDepartmentFilter) {
        const optionW = document.createElement("option");
        optionW.value = name;
        optionW.textContent = name;
        weeklyRiskDepartmentFilter.appendChild(optionW);
      }
    });
    deptMinutesFilter.value = current;
    analyticsDepartmentFilter.value = currentAnalytics;
    if (weeklyRiskDepartmentFilter) {
      weeklyRiskDepartmentFilter.value = currentWeekly;
    }
  } catch (_error) {
    // silent
  }
}

async function loadAnalyticsPostures() {
  try {
    const response = await fetch("/api/admin/department-posture-types");
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    const current = analyticsPostureFilter.value;
    analyticsPostureFilter.innerHTML = `<option value="">All Postures</option>`;
    payload.postures.forEach((name) => {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      analyticsPostureFilter.appendChild(option);
    });
    analyticsPostureFilter.value = current;
  } catch (_error) {
    // silent
  }
}

async function loadAdminWorkTypes() {
  try {
    const response = await fetch("/api/admin/work-types/options");
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    const values = payload.work_types || [];
    const currentDeclared = editDeclaredWork?.value || "";
    const currentVerified = editVerifiedWork?.value || "";
    if (editDeclaredWork) {
      editDeclaredWork.innerHTML = `<option value="">Select Work Type</option>`;
      values.forEach((name) => {
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        editDeclaredWork.appendChild(option);
      });
      if (currentDeclared) {
        ensureSelectOption(editDeclaredWork, currentDeclared);
        editDeclaredWork.value = currentDeclared;
      }
    }
    if (editVerifiedWork) {
      editVerifiedWork.innerHTML = `<option value="">Select Work Type</option>`;
      values.forEach((name) => {
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        editVerifiedWork.appendChild(option);
      });
      if (currentVerified) {
        ensureSelectOption(editVerifiedWork, currentVerified);
        editVerifiedWork.value = currentVerified;
      }
    }
  } catch (_error) {
    // silent
  }
}

async function refreshEmployees() {
  try {
    const params = new URLSearchParams();
    if (departmentFilter.value) {
      params.set("department", departmentFilter.value);
    }
    const search = (employeeSearchInput?.value || "").trim();
    if (search) {
      params.set("search", search);
    }
    const response = await fetch(`/api/admin/employees?${params.toString()}`);
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;

    employeesBody.innerHTML = "";
    payload.employees.forEach((row) => {
      const tr = document.createElement("tr");
      const level = row.posture_risk_level || "LOW";
      const shift = row.shift_start_time && row.shift_end_time
        ? `${row.shift_start_time} - ${row.shift_end_time}`
        : "-";
      tr.innerHTML = `
        <td>${row.username || "-"}</td>
        <td>${row.department || "-"}</td>
        <td>${row.verified_work_type || "-"}</td>
        <td>${row.work_hours_per_day !== null && row.work_hours_per_day !== undefined ? `${row.work_hours_per_day} h` : "-"}</td>
        <td><span class="${riskClass(level)}">${level}</span></td>
        <td>${row.posture_risk_score ? `${row.posture_risk_score}%` : "-"}</td>
        <td>${row.break_interval_minutes ? `${row.break_interval_minutes} min` : "-"}</td>
        <td>${row.posture_check_interval_minutes ? `${row.posture_check_interval_minutes} min` : "-"}</td>
        <td>${shift}</td>
        <td><span class="${riskClass(row.weekly_risk_level || "LOW")}">${row.weekly_risk_level || "LOW"} (${row.weekly_risk_score ?? 0}%)</span></td>
        <td>${row.weekly_total_minutes ? `${row.weekly_total_minutes} min` : "0 min"}</td>
        <td>
          <button type="button" class="icon-btn view-details-btn" data-username="${esc(row.username || "")}" title="View Details">👁</button>
          <button type="button" class="icon-btn edit-employee-btn" data-username="${esc(row.username || "")}" title="Edit Employee">✎</button>
        </td>
      `;
      employeesBody.appendChild(tr);
    });

    document.querySelectorAll(".view-details-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const username = btn.getAttribute("data-username") || "";
        if (!username) return;
        selectedEmployee = username;
        loadEmployeeDetails(username);
      });
    });
    document.querySelectorAll(".edit-employee-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const username = btn.getAttribute("data-username") || "";
        if (!username) return;
        selectedEmployee = username;
        loadEmployeeDetails(username, true);
      });
    });
  } catch (_error) {
    // silent
  }
}

async function refreshWeeklyDepartmentRisk() {
  if (!weeklyDeptRiskBody) return;
  if (weeklyRiskStatus) {
    weeklyRiskStatus.textContent = "Loading weekly risk data...";
  }
  try {
    const params = new URLSearchParams();
    if (weeklyRiskDepartmentFilter?.value) {
      params.set("department", weeklyRiskDepartmentFilter.value);
    }
    const response = await fetch(`/api/admin/weekly-risk?${params.toString()}`);
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      if (weeklyRiskStatus) {
        weeklyRiskStatus.textContent = payload.error || "Could not load weekly risk.";
      }
      return;
    }
    if (weeklyEmployeeRiskBody) {
      weeklyEmployeeRiskBody.innerHTML = "";
      (payload.by_employee || []).forEach((row) => {
        const postureMap = row.weekly_posture_minutes || {};
        let topPosture = "-";
        let topMinutes = 0;
        Object.entries(postureMap).forEach(([name, mins]) => {
          const m = Number(mins || 0);
          if (m > topMinutes) {
            topMinutes = m;
            topPosture = String(name || "-");
          }
        });
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${row.username || "-"}</td>
          <td>${row.department || "-"}</td>
          <td><span class="${riskClass(row.weekly_risk_level || "LOW")}">${row.weekly_risk_level || "LOW"} (${row.weekly_risk_score ?? 0}%)</span></td>
          <td>${row.weekly_total_minutes ? `${row.weekly_total_minutes} min` : "0 min"}</td>
          <td>${topPosture}${topMinutes > 0 ? ` (${topMinutes} min)` : ""}</td>
        `;
        weeklyEmployeeRiskBody.appendChild(tr);
      });
      if (!weeklyEmployeeRiskBody.children.length) {
        const tr = document.createElement("tr");
        tr.innerHTML = `<td colspan="5">No weekly employee risk data found.</td>`;
        weeklyEmployeeRiskBody.appendChild(tr);
      }
    }
    weeklyDeptRiskBody.innerHTML = "";
    (payload.by_department || []).forEach((row) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${row.department || "-"}</td>
        <td>${row.employee_count ?? 0}</td>
        <td><span class="${riskClass(row.avg_weekly_risk_level || "LOW")}">${row.avg_weekly_risk_level || "LOW"} (${row.avg_weekly_risk_score ?? 0}%)</span></td>
        <td>${row.weekly_total_minutes ? `${row.weekly_total_minutes} min` : "0 min"}</td>
        <td>${row.high_count ?? 0}</td>
        <td>${row.medium_count ?? 0}</td>
        <td>${row.low_count ?? 0}</td>
      `;
      weeklyDeptRiskBody.appendChild(tr);
    });
    if (!weeklyDeptRiskBody.children.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="7">No weekly department risk data found.</td>`;
      weeklyDeptRiskBody.appendChild(tr);
    }
    if (weeklyRiskStatus) {
      weeklyRiskStatus.textContent = "Showing weekly employee and department risk for last 7 days.";
    }
  } catch (error) {
    if (weeklyRiskStatus) {
      weeklyRiskStatus.textContent = `Weekly risk error: ${error.message}`;
    }
  }
}

function populateEditForm(payload) {
  if (!editEmployeeForm) return;
  if (editEmployeeSection) {
    editEmployeeSection.classList.remove("hidden");
  }
  const employee = payload.employee || {};
  const prefs = payload.preferences || {};
  const shift = payload.shift_settings || {};
  editUsername.value = employee.username || "";
  const dept = employee.department || "General";
  if (editDepartment) {
    if (!Array.from(editDepartment.options).some((opt) => opt.value === dept)) {
      const option = document.createElement("option");
      option.value = dept;
      option.textContent = dept;
      editDepartment.appendChild(option);
    }
    editDepartment.value = dept;
  }
  ensureSelectOption(editDeclaredWork, prefs.declared_work_type || "");
  ensureSelectOption(editVerifiedWork, prefs.verified_work_type || "");
  editDeclaredWork.value = prefs.declared_work_type || "";
  editVerifiedWork.value = prefs.verified_work_type || "";
  editHistoryText.value = prefs.history_text || "";
  editWorkHours.value = prefs.work_hours_per_day ?? 8;
  editBreakInterval.value = prefs.break_interval_minutes ?? 30;
  editPostureCheckInterval.value = prefs.posture_check_interval_minutes ?? 20;
  editShiftStart.value = shift.shift_start_time || "09:00";
  editShiftEnd.value = shift.shift_end_time || "17:00";
  editEmployeeStatus.textContent = `Editing ${employee.username || "-"}. Update values and click Save Employee.`;
}

function resetAngleImagePanel(message = "Click the image icon to load extracted angles image.") {
  if (angleImageSection) {
    angleImageSection.classList.add("hidden");
  }
  if (angleImageStatus) {
    angleImageStatus.textContent = message;
  }
  if (angleImagePreview) {
    angleImagePreview.src = "";
  }
}

async function loadEmployeeAngleImage(username) {
  if (!username) {
    if (angleImageStatus) {
      angleImageStatus.textContent = "Select an employee first.";
    }
    return;
  }
  if (angleImageSection) {
    angleImageSection.classList.remove("hidden");
  }
  if (angleImageStatus) {
    angleImageStatus.textContent = `Generating extracted angles image for ${username}...`;
  }
  try {
    const params = new URLSearchParams({ username });
    const response = await fetch(`/api/admin/employee-angle-image?${params.toString()}`);
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      if (angleImageStatus) {
        angleImageStatus.textContent = payload.error || "Could not load extracted angles image.";
      }
      if (angleImagePreview) {
        angleImagePreview.src = "";
      }
      return;
    }

    if (angleImagePreview) {
      angleImagePreview.src = payload.image_url || "";
    }
    if (angleImageStatus) {
      angleImageStatus.textContent = `Showing extracted angles image from baseline: ${payload.baseline_image_name || "-"}`;
    }
  } catch (error) {
    if (angleImageStatus) {
      angleImageStatus.textContent = `Angle image error: ${error.message}`;
    }
    if (angleImagePreview) {
      angleImagePreview.src = "";
    }
  }
}

async function loadEmployeeDetails(username, openEdit = false) {
  employeeDetailsStatus.textContent = `Loading details for ${username}...`;
  resetAngleImagePanel();
  try {
    const params = new URLSearchParams({ username });
    const response = await fetch(`/api/admin/employee-details?${params.toString()}`);
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      employeeDetailsStatus.textContent = payload.error || "Could not load employee details.";
      return;
    }

    const employee = payload.employee || {};
    const shift = payload.shift_settings || {};
    const prefs = payload.preferences || {};
    detailUsername.textContent = employee.username || "-";
    detailDepartment.textContent = employee.department || "-";
    detailShift.textContent = `${shift.shift_start_time || "-"} - ${shift.shift_end_time || "-"}`;
    detailLastLogin.textContent = employee.last_login_at || "-";
    detailVerifiedWork.textContent = prefs.verified_work_type || "-";
    detailWorkHours.textContent =
      prefs.work_hours_per_day !== null && prefs.work_hours_per_day !== undefined
        ? `${prefs.work_hours_per_day} h`
        : "-";
    detailBreakInterval.textContent = prefs.break_interval_minutes ? `${prefs.break_interval_minutes} min` : "-";

    scheduledLogsBody.innerHTML = "";
    (payload.scheduled_notifications || []).forEach((row) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${row.sent_at || "-"}</td>
        <td>${row.shift_hour || "-"}</td>
        <td>${row.posture_type || "-"}</td>
        <td>${row.duration_minutes ? `${row.duration_minutes} min` : "-"}</td>
        <td>${row.status || "-"}</td>
        <td>${row.final_message || "-"}</td>
      `;
      scheduledLogsBody.appendChild(tr);
    });
    if (!scheduledLogsBody.children.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="6">No scheduled notification log yet.</td>`;
      scheduledLogsBody.appendChild(tr);
    }

    if (recentPostureLogsBody) {
      recentPostureLogsBody.innerHTML = "";
      (payload.recent_posture_logs || []).forEach((row) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${row.logged_at || "-"}</td>
          <td>${row.posture_type || "-"}</td>
          <td>${row.duration_minutes ? `${row.duration_minutes} min` : "-"}</td>
          <td>${row.note || "-"}</td>
        `;
        recentPostureLogsBody.appendChild(tr);
      });
      if (!recentPostureLogsBody.children.length) {
        const tr = document.createElement("tr");
        tr.innerHTML = `<td colspan="4">No posture duration logs yet.</td>`;
        recentPostureLogsBody.appendChild(tr);
      }
    }

    scheduledPreviewBody.innerHTML = "";
    (payload.scheduled_preview || []).forEach((row) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${row.shift_hour || "-"}</td>
        <td>${row.preview_message || "-"}</td>
      `;
      scheduledPreviewBody.appendChild(tr);
    });
    if (!scheduledPreviewBody.children.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="2">No schedule preview available.</td>`;
      scheduledPreviewBody.appendChild(tr);
    }

    const scheduleToday = payload.schedule_status_today || {};
    const summary = scheduleToday.summary || {};
    detailScheduleExpected.textContent = summary.expected ?? 0;
    detailScheduleSent.textContent = summary.sent ?? 0;
    detailSchedulePending.textContent = summary.pending ?? 0;
    detailScheduleMissed.textContent = summary.missed ?? 0;
    detailScheduleNotLogged.textContent = summary.not_logged ?? 0;

    detailScheduleBody.innerHTML = "";
    (scheduleToday.slots || []).forEach((row) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${row.slot_index || "-"}</td>
        <td>${row.planned_time || "-"}</td>
        <td><span class="${scheduleStatusClass(row.status || "")}">${row.status || "-"}</span></td>
        <td>${row.time_left_minutes > 0 ? `${row.time_left_minutes} min` : "-"}</td>
      `;
      detailScheduleBody.appendChild(tr);
    });
    if (!detailScheduleBody.children.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="4">No schedule slot data.</td>`;
      detailScheduleBody.appendChild(tr);
    }

    employeeDetailsStatus.textContent = `Showing details for ${username}.`;
    if (openEdit) {
      populateEditForm(payload);
    } else if (editEmployeeSection) {
      editEmployeeSection.classList.add("hidden");
    }
  } catch (error) {
    employeeDetailsStatus.textContent = `Employee details error: ${error.message}`;
  }
}

async function refreshDeptMinutesTable() {
  try {
    const params = new URLSearchParams();
    if (deptMinutesFilter.value) {
      params.set("department", deptMinutesFilter.value);
    }
    const response = await fetch(`/api/admin/department-posture-minutes?${params.toString()}`);
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    deptMinutesBody.innerHTML = "";
    payload.rows.forEach((row) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${row.department || "-"}</td>
        <td>${row.posture || "-"}</td>
        <td><input type="text" class="dept-mins-input" data-department="${esc(row.department || "")}" data-posture="${esc(row.posture || "")}" value="${row.minutes || 0}" style="width:90px" disabled></td>
        <td>${row.updated_at || "-"}</td>
        <td>
          <button type="button" class="icon-btn edit-dept-mins-btn" data-department="${esc(row.department || "")}" data-posture="${esc(row.posture || "")}" title="Edit Minutes">✎</button>
          <button type="button" class="update-dept-mins-btn" data-department="${esc(row.department || "")}" data-posture="${esc(row.posture || "")}" disabled>Update</button>
        </td>
      `;
      deptMinutesBody.appendChild(tr);
    });

    if (!deptMinutesBody.children.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="5">No department posture minutes found.</td>`;
      deptMinutesBody.appendChild(tr);
      return;
    }

    document.querySelectorAll(".edit-dept-mins-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const department = btn.getAttribute("data-department") || "";
        const posture = btn.getAttribute("data-posture") || "";
        const input = Array.from(document.querySelectorAll(".dept-mins-input")).find(
          (el) =>
            (el.getAttribute("data-department") || "") === department &&
            (el.getAttribute("data-posture") || "") === posture
        );
        const updateBtn = Array.from(document.querySelectorAll(".update-dept-mins-btn")).find(
          (el) =>
            (el.getAttribute("data-department") || "") === department &&
            (el.getAttribute("data-posture") || "") === posture
        );
        if (!input || !updateBtn) return;
        input.disabled = false;
        updateBtn.disabled = false;
        input.focus();
        input.select?.();
      });
    });

    document.querySelectorAll(".update-dept-mins-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const department = btn.getAttribute("data-department") || "";
        const posture = btn.getAttribute("data-posture") || "";
        const input = Array.from(document.querySelectorAll(".dept-mins-input")).find(
          (el) =>
            (el.getAttribute("data-department") || "") === department &&
            (el.getAttribute("data-posture") || "") === posture
        );
        const minutes = Number.parseInt(input?.value || "0", 10);
        if (!minutes || minutes <= 0) {
          deptMinutesUploadStatus.textContent = "Minutes must be a positive number.";
          return;
        }
        const response = await fetch("/api/admin/department-posture-minutes/update", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ department, posture, minutes }),
        });
        const payloadUpdate = await response.json();
        if (!response.ok || !payloadUpdate.ok) {
          deptMinutesUploadStatus.textContent = payloadUpdate.error || "Could not update existing minutes.";
          return;
        }
        const action = payloadUpdate.result?.inserted ? "Added" : "Updated";
        deptMinutesUploadStatus.textContent = `${action} ${department} / ${posture} to ${minutes} minutes.`;
        if (input) {
          input.disabled = true;
        }
        btn.disabled = true;
        await refreshDeptMinutesTable();
        await refreshAnalytics();
      });
    });
  } catch (_error) {
    // silent
  }
}

function colorFromLabel(label) {
  const text = String(label || "Unknown");
  let hash = 0;
  for (let i = 0; i < text.length; i += 1) {
    hash = ((hash << 5) - hash) + text.charCodeAt(i);
    hash |= 0;
  }
  return PIE_COLORS[Math.abs(hash) % PIE_COLORS.length];
}

function renderPieChart(container, legendContainer, rows, unitLabel = "employees", colorResolver = null) {
  const values = rows
    .map((row) => Number(row.value || 0))
    .filter((value) => Number.isFinite(value) && value > 0);
  const labels = rows
    .map((row) => String(row.label || "Unknown"))
    .filter((_label, idx) => idx < values.length);

  if (!values.length) {
    container.style.background = "conic-gradient(#d8e0e5 0 100%)";
    legendContainer.className = "pie-legend";
    legendContainer.innerHTML = `<div class="pie-legend-item">No data for this filter.</div>`;
    return;
  }

  const total = values.reduce((acc, value) => acc + value, 0);
  let acc = 0;
  const stops = values.map((value, idx) => {
    const start = (acc / total) * 100;
    acc += value;
    const end = (acc / total) * 100;
    const color = typeof colorResolver === "function"
      ? colorResolver(labels[idx], idx)
      : PIE_COLORS[idx % PIE_COLORS.length];
    return `${color} ${start}% ${end}%`;
  });
  container.style.background = `conic-gradient(${stops.join(",")})`;

  legendContainer.className = "pie-legend";
  legendContainer.innerHTML = labels
    .map((label, idx) => {
      const color = typeof colorResolver === "function"
        ? colorResolver(label, idx)
        : PIE_COLORS[idx % PIE_COLORS.length];
      const value = values[idx];
      const pct = ((value / total) * 100).toFixed(1);
      return `<div class="pie-legend-item"><span class="pie-dot" style="background:${color}"></span>${label}: ${value} ${unitLabel} (${pct}%)</div>`;
    })
    .join("");
}

function renderIntervalBarGraph(rows) {
  if (!intervalBarGraph) return;
  const list = (rows || [])
    .map((row) => ({
      label: String(row.label || "Unknown"),
      value: Number(row.value || 0),
    }))
    .filter((row) => Number.isFinite(row.value) && row.value > 0);

  if (!list.length) {
    intervalBarGraph.innerHTML = `<div class="status">No interval data for this filter.</div>`;
    return;
  }

  const maxValue = Math.max(...list.map((row) => row.value), 1);
  intervalBarGraph.innerHTML = list
    .map((row) => {
      const pct = Math.max(6, Math.round((row.value / maxValue) * 100));
      return `
        <div class="bar-row">
          <div class="bar-label">${row.label}</div>
          <div class="bar-track">
            <div class="bar-fill" style="width:${pct}%"></div>
          </div>
          <div class="bar-value">${row.value} min</div>
        </div>
      `;
    })
    .join("");
}

async function refreshAnalytics() {
  try {
    const params = new URLSearchParams();
    if (analyticsDepartmentFilter.value) {
      params.set("department", analyticsDepartmentFilter.value);
    }
    if (analyticsPostureFilter.value) {
      params.set("posture", analyticsPostureFilter.value);
    }
    const response = await fetch(`/api/admin/department-posture-analytics?${params.toString()}`);
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    const data = payload.data || {};
    analyticsTotalMinutes.textContent = data.total_employees || 0;
    analyticsRecordCount.textContent = data.branch_count || 0;

    const d = data.filters?.department || "All Departments";
    const p = data.filters?.posture || "All Postures";
    analyticsStatus.textContent = `Filters -> Department: ${d}, Posture: ${p}`;

    renderPieChart(
      departmentPieGraph,
      departmentPieLegend,
      data.by_department || [],
      "employees",
      (label) => DEPARTMENT_COLORS[String(label || "").trim()] || colorFromLabel(label)
    );
    renderPieChart(posturePieGraph, posturePieLegend, data.by_posture || [], "employees");
    renderPieChart(
      riskPieGraph,
      riskPieLegend,
      data.by_risk || [],
      "employees",
      (label) => RISK_COLORS[String(label || "").trim().toUpperCase()] || colorFromLabel(label)
    );
    renderIntervalBarGraph(data.interval_by_department || []);
  } catch (_error) {
    // silent
  }
}

function renderSelectOptions(selectEl, values, firstLabel) {
  if (!selectEl) return;
  const current = selectEl.value;
  selectEl.innerHTML = `<option value="">${firstLabel}</option>`;
  values.forEach((value) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = value;
    selectEl.appendChild(option);
  });
  selectEl.value = current;
}

async function loadGuidanceOptions() {
  try {
    const response = await fetch("/api/admin/guidance-options");
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;
    const postures = payload.posture_types || [];
    const pains = payload.pain_keywords || [];
    renderSelectOptions(guidancePostureType, postures, "Any Posture");
    renderSelectOptions(guidanceFilterPosture, postures, "All Postures");
    renderSelectOptions(guidancePainKeyword, pains, "Any Pain Area");
    renderSelectOptions(guidanceFilterPain, pains, "All Pain Areas");
  } catch (_error) {
    // silent
  }
}

async function refreshGuidanceRules() {
  try {
    const params = new URLSearchParams();
    if ((guidanceFilterPosture?.value || "").trim()) {
      params.set("posture_type", guidanceFilterPosture.value.trim());
    }
    if ((guidanceFilterRisk?.value || "").trim()) {
      params.set("risk_level", guidanceFilterRisk.value.trim());
    }
    if ((guidanceFilterPain?.value || "").trim()) {
      params.set("pain_keyword", guidanceFilterPain.value.trim());
    }
    const response = await fetch(`/api/admin/guidance-rules?${params.toString()}`);
    const payload = await response.json();
    if (!response.ok || !payload.ok) return;

    guidanceRulesBody.innerHTML = "";
    (payload.rules || []).forEach((row) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${row.id ?? "-"}</td>
        <td>${row.posture_type || "Any"}</td>
        <td>${row.risk_level || "Any"}</td>
        <td>${row.pain_keyword || "Any"}</td>
        <td>${row.priority ?? 100}</td>
        <td>${row.do_text || "-"}</td>
        <td>${row.dont_text || "-"}</td>
      `;
      guidanceRulesBody.appendChild(tr);
    });
    if (!guidanceRulesBody.children.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="7">No guidance rules found for selected filters.</td>`;
      guidanceRulesBody.appendChild(tr);
    }
  } catch (_error) {
    // silent
  }
}

async function checkAlertsForNotification() {
  if (!("Notification" in window)) {
    return;
  }
  if (Notification.permission !== "granted") {
    return;
  }

  try {
    const response = await fetch("/api/admin/alerts");
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      return;
    }

    payload.alerts.forEach((alert) => {
      if (seenAlerts.has(alert.alert_id)) {
        return;
      }
      seenAlerts.add(alert.alert_id);
      new Notification(alert.title, {
        body: `${alert.message} | ${alert.created_at}`,
      });
    });
  } catch (_error) {
    // Keep silent for demo polling.
  }
}

enableNotifyBtn.addEventListener("click", async () => {
  if (!("Notification" in window)) {
    notifyStatus.textContent = "Browser notifications are not supported.";
    return;
  }

  const permission = await Notification.requestPermission();
  if (permission === "granted") {
    notifyStatus.textContent = "Notifications enabled. New high-risk cases will show alerts.";
    await checkAlertsForNotification();
  } else {
    notifyStatus.textContent = "Notification permission was denied.";
  }
});

departmentFilter.addEventListener("change", refreshEmployees);
employeeSearchInput?.addEventListener("input", () => {
  refreshEmployees();
});

workTypeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(workTypeForm);
  workTypeStatus.textContent = "Uploading images, calculating reference angles, and saving...";

  try {
    const response = await fetch("/api/admin/work-types", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      workTypeStatus.textContent = payload.error || "Could not save work type.";
      return;
    }

    const saved = payload.saved || {};
    const ref = saved.reference || {};
    outWtName.textContent = saved.work_type || "-";
    outWtCategory.textContent = saved.category || "-";
    outWtNeck.textContent = `${ref.neck_angle ?? "-"} deg`;
    outWtBack.textContent = `${ref.back_angle ?? "-"} deg`;
    outWtShoulder.textContent = `${ref.shoulder_tilt ?? "-"} deg`;
    outWtWrist.textContent = `${ref.wrist_extension ?? "-"} deg`;
    workTypeStatus.textContent = `Saved. Correct processed ${payload.processed_count}, correct failed ${payload.failed_count}, stored correct ${payload.stored_correct_images || 0}, stored incorrect ${payload.stored_incorrect_images || 0}.`;

    await loadDepartments();
  } catch (error) {
    workTypeStatus.textContent = `Error: ${error.message}`;
  }
});

hourlyMessagesUploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(hourlyMessagesUploadForm);
  hourlyMessagesUploadStatus.textContent = "Uploading hourly messages JSON...";
  try {
    const response = await fetch("/api/admin/hourly-messages/upload", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      hourlyMessagesUploadStatus.textContent = payload.error || "Upload failed.";
      return;
    }
    hourlyMessagesUploadStatus.textContent = payload.message || "Hourly messages uploaded.";
  } catch (error) {
    hourlyMessagesUploadStatus.textContent = `Error: ${error.message}`;
  }
});

deptMinutesUploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(deptMinutesUploadForm);
  deptMinutesUploadStatus.textContent = "Uploading department posture minutes Excel...";
  try {
    const response = await fetch("/api/admin/department-posture-minutes/upload", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      deptMinutesUploadStatus.textContent = payload.error || "Upload failed.";
      return;
    }
    const s = payload.summary || {};
    deptMinutesUploadStatus.textContent = `Imported rows=${s.total_rows || 0}, inserted=${s.inserted || 0}, updated=${s.updated || 0}, skipped=${s.skipped || 0}.`;
    await loadDeptMinutesDepartments();
    await refreshDeptMinutesTable();
    await refreshAnalytics();
  } catch (error) {
    deptMinutesUploadStatus.textContent = `Error: ${error.message}`;
  }
});

deptMinutesFilter.addEventListener("change", refreshDeptMinutesTable);
refreshDeptMinutesBtn.addEventListener("click", refreshDeptMinutesTable);
analyticsDepartmentFilter.addEventListener("change", refreshAnalytics);
analyticsPostureFilter.addEventListener("change", refreshAnalytics);
weeklyRiskDepartmentFilter?.addEventListener("change", refreshWeeklyDepartmentRisk);
refreshWeeklyRiskBtn?.addEventListener("click", refreshWeeklyDepartmentRisk);
guidanceFilterPosture?.addEventListener("change", refreshGuidanceRules);
guidanceFilterRisk?.addEventListener("change", refreshGuidanceRules);
guidanceFilterPain?.addEventListener("change", refreshGuidanceRules);
refreshGuidanceRulesBtn?.addEventListener("click", refreshGuidanceRules);

guidanceRuleForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const body = {
    posture_type: (guidancePostureType?.value || "").trim(),
    risk_level: (guidanceRiskLevel?.value || "").trim(),
    pain_keyword: (guidancePainKeyword?.value || "").trim(),
    priority: Number.parseInt(guidancePriority?.value || "100", 10) || 100,
    do_text: (guidanceDoText?.value || "").trim(),
    dont_text: (guidanceDontText?.value || "").trim(),
  };
  guidanceRuleStatus.textContent = "Saving guidance rule...";
  try {
    const response = await fetch("/api/admin/guidance-rules", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      guidanceRuleStatus.textContent = payload.error || "Could not save guidance rule.";
      return;
    }
    guidanceRuleStatus.textContent = payload.message || "Guidance rule added.";
    if (guidanceDoText) guidanceDoText.value = "";
    if (guidanceDontText) guidanceDontText.value = "";
    await loadGuidanceOptions();
    await refreshGuidanceRules();
  } catch (error) {
    guidanceRuleStatus.textContent = `Error: ${error.message}`;
  }
});

openEditBtn?.addEventListener("click", async () => {
  if (!selectedEmployee) {
    employeeDetailsStatus.textContent = "Select an employee first, then click Edit Selected Employee.";
    return;
  }
  await loadEmployeeDetails(selectedEmployee, true);
});

openAngleImageBtn?.addEventListener("click", async () => {
  if (!selectedEmployee) {
    employeeDetailsStatus.textContent = "Select an employee first, then click the image icon.";
    return;
  }
  await loadEmployeeAngleImage(selectedEmployee);
});

editEmployeeForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const username = (editUsername?.value || "").trim();
  if (!username) {
    editEmployeeStatus.textContent = "Select an employee first using the edit icon.";
    return;
  }
  const body = {
    username,
    department: (editDepartment?.value || "").trim(),
    declared_work_type: (editDeclaredWork?.value || "").trim(),
    verified_work_type: (editVerifiedWork?.value || "").trim(),
    history_text: (editHistoryText?.value || "").trim(),
    work_hours_per_day: Number.parseFloat(editWorkHours?.value || "8"),
    break_interval_minutes: Number.parseInt(editBreakInterval?.value || "30", 10),
    posture_check_interval_minutes: Number.parseInt(editPostureCheckInterval?.value || "20", 10),
    shift_start_time: (editShiftStart?.value || "").trim(),
    shift_end_time: (editShiftEnd?.value || "").trim(),
  };
  editEmployeeStatus.textContent = `Saving ${username}...`;
  try {
    const response = await fetch("/api/admin/employee-update", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      editEmployeeStatus.textContent = payload.error || "Could not update employee.";
      return;
    }
    editEmployeeStatus.textContent = payload.message || "Employee updated.";
    await loadDepartments();
    await loadDeptMinutesDepartments();
    await refreshDashboard();
    await refreshEmployees();
    await refreshAnalytics();
    await refreshDeptMinutesTable();
    await loadEmployeeDetails(username, true);
  } catch (error) {
    editEmployeeStatus.textContent = `Update error: ${error.message}`;
  }
});

refreshDashboard();
loadDepartments();
loadAdminWorkTypes();
refreshEmployees();
loadDeptMinutesDepartments();
loadAnalyticsPostures();
refreshDeptMinutesTable();
refreshAnalytics();
refreshWeeklyDepartmentRisk();
loadGuidanceOptions();
refreshGuidanceRules();
setupSectionNav();
setInterval(refreshDashboard, 20000);
setInterval(checkAlertsForNotification, 7000);
setInterval(refreshEmployees, 25000);
setInterval(refreshDeptMinutesTable, 30000);
setInterval(refreshAnalytics, 30000);
setInterval(refreshWeeklyDepartmentRisk, 40000);
setInterval(refreshGuidanceRules, 35000);
setInterval(() => {
  if (selectedEmployee) {
    loadEmployeeDetails(selectedEmployee);
  }
}, 30000);
