// index.js — app_skeleton
// Vanilla JS only. No build tools. Bootstrap handles layout and UI toggles.

// ── DOM Helpers ───────────────────────────────────────────────────────────────

function el(id) {
  return document.getElementById(id);
}

/** Escape HTML to prevent XSS when inserting untrusted text. */
function esc(str) {
  if (str == null) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showError(elementId, msg) {
  const e = el(elementId);
  e.textContent = msg;
  e.style.display = msg ? "" : "none";
}

function setLoading(btnId, loading, idleLabel) {
  const btn = el(btnId);
  btn.disabled = loading;
  btn.innerHTML = loading
    ? '<span class="spinner-border spinner-border-sm me-1" role="status"></span> Loading…'
    : idleLabel;
}

// ── API Helpers ───────────────────────────────────────────────────────────────

/**
 * POST to the sync channel for this app.
 * Go Core proxies the request to the runner and returns the JSON result.
 */
async function syncCall(body) {
  const res = await fetch("/api/sync/app_skeleton", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const text = await res.text();
  let data;
  try {
    data = JSON.parse(text);
  } catch (_) {
    throw new Error(text);
  }
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

/**
 * POST to the async channel for this app.
 * Returns immediately with { job_id, status: "pending" }.
 * Poll /api/async/jobs/<job_id> for progress and the final result.
 */
async function asyncCall(body) {
  const res = await fetch("/api/async/app_skeleton", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const text = await res.text();
  let data;
  try {
    data = JSON.parse(text);
  } catch (_) {
    throw new Error(text);
  }
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

// ── Tab Switching ─────────────────────────────────────────────────────────────

document.querySelectorAll("[data-tab]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-tab]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");

    const tab = btn.dataset.tab;
    el("pane-main").style.display = tab === "main" ? "" : "none";
    // add more panes here as needed
  });
});

// ── Main Pane ─────────────────────────────────────────────────────────────────

el("btn-submit").addEventListener("click", handleSubmit);
el("input-example").addEventListener("keydown", (e) => {
  if (e.key === "Enter") handleSubmit();
});

async function handleSubmit() {
  const value = el("input-example").value.trim();
  if (!value) {
    showError("error-main", "Please enter a value.");
    return;
  }
  showError("error-main", "");
  setLoading("btn-submit", true, "Submit");

  try {
    const data = await syncCall({ action: "my_sync_action", value });
    el("result-json").textContent = JSON.stringify(data, null, 2);
    el("result-card").style.display = "";
  } catch (err) {
    showError("error-main", err.message);
    el("result-card").style.display = "none";
  } finally {
    setLoading("btn-submit", false, "Submit");
  }
}
