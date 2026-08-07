/* api.js - thin fetch wrapper + toast notifications used across the app shell */

let _activeRequests = 0;

function _progressStart() {
  _activeRequests++;
  const bar = document.getElementById("top-progress");
  if (!bar) return;
  bar.classList.add("active");
  bar.style.transition = "none";
  bar.style.width = "0%";
  // Force reflow so the transition below actually animates from 0%.
  void bar.offsetWidth;
  bar.style.transition = "width 0.4s cubic-bezier(.2,.7,.3,1), opacity 0.3s ease";
  requestAnimationFrame(() => { bar.style.width = "72%"; });
}

function _progressEnd() {
  _activeRequests = Math.max(0, _activeRequests - 1);
  const bar = document.getElementById("top-progress");
  if (!bar) return;
  if (_activeRequests > 0) return;
  bar.style.width = "100%";
  setTimeout(() => {
    if (_activeRequests > 0) return;
    bar.classList.remove("active");
    bar.style.width = "0%";
  }, 260);
}

const API = {
  async _request(method, path, body) {
    const opts = { method, headers: {} };
    if (body !== undefined) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    _progressStart();
    let res;
    try {
      res = await fetch(path, opts);
    } catch (err) {
      _progressEnd();
      throw new Error("Network error - is the server running?");
    }
    let data = null;
    const text = await res.text();
    if (text) {
      try { data = JSON.parse(text); } catch { data = text; }
    }
    _progressEnd();
    if (!res.ok) {
      const detail = (data && data.detail) ? data.detail : `Request failed (${res.status})`;
      throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }
    return data;
  },
  get(path) { return this._request("GET", path); },
  post(path, body) { return this._request("POST", path, body ?? {}); },
  put(path, body) { return this._request("PUT", path, body ?? {}); },
  del(path) { return this._request("DELETE", path); },
};

const TOAST_ICONS = {
  success: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M20 6L9 17l-5-5"/></svg>',
  error: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/></svg>',
  info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><path d="M12 16v-5M12 8h.01"/></svg>',
};

function toast(message, type = "info") {
  const stack = document.getElementById("toast-stack");
  if (!stack) return;
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  const iconColor = type === "success" ? "var(--accent-2)" : type === "error" ? "var(--danger)" : "var(--accent)";
  el.innerHTML = `<span style="color:${iconColor};width:16px;height:16px;flex-shrink:0;display:inline-flex;">${TOAST_ICONS[type] || TOAST_ICONS.info}</span><span>${escapeHtml(message)}</span>`;
  stack.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transform = "translateX(8px)";
    el.style.transition = "opacity .25s ease, transform .25s ease";
    setTimeout(() => el.remove(), 260);
  }, 3600);
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#039;");
}

function timeAgo(iso) {
  const diff = (Date.now() - new Date(iso + (iso.endsWith("Z") ? "" : "Z"))) / 1000;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  if (diff < 2592000) return `${Math.floor(diff / 86400)}d ago`;
  return new Date(iso).toLocaleDateString();
}

function debounce(fn, ms = 300) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

function copyToClipboard(text, label = "Copied to clipboard") {
  navigator.clipboard.writeText(text).then(() => toast(label, "success"))
    .catch(() => toast("Could not copy to clipboard", "error"));
}

function downloadFile(filename, content, mime = "text/plain") {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(url);
}

/** Animates a number counting up inside `el` from 0 (or its current value) to `target`. */
function countUp(el, target, opts = {}) {
  if (!el) return;
  const duration = opts.duration ?? 700;
  const decimals = opts.decimals ?? 0;
  const prefix = opts.prefix ?? "";
  const suffix = opts.suffix ?? "";
  const start = 0;
  const startTime = performance.now();
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (prefersReduced) {
    el.textContent = `${prefix}${target.toFixed(decimals)}${suffix}`;
    return;
  }
  function frame(now) {
    const progress = Math.min(1, (now - startTime) / duration);
    const eased = 1 - Math.pow(1 - progress, 3); // ease-out-cubic
    const value = start + (target - start) * eased;
    el.textContent = `${prefix}${value.toFixed(decimals)}${suffix}`;
    if (progress < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

/** Builds an inline SVG radial gauge (0-100) with a label under it. Returns an HTML string. */
function scoreGaugeHtml(value, { size = 132, stroke = 10, label = "", id = "" } = {}) {
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, value));
  const offset = circumference * (1 - clamped / 100);
  const cx = size / 2, cy = size / 2;
  const gaugeId = id || `gauge-${Math.random().toString(36).slice(2, 8)}`;
  return `
    <div class="score-gauge" style="width:${size}px;">
      <svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}">
        <defs>
          <linearGradient id="${gaugeId}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="var(--accent)"/>
            <stop offset="100%" stop-color="var(--accent-2)"/>
          </linearGradient>
        </defs>
        <circle cx="${cx}" cy="${cy}" r="${radius}" fill="none" stroke="var(--panel-raised)" stroke-width="${stroke}"/>
        <circle class="gauge-fill" cx="${cx}" cy="${cy}" r="${radius}" fill="none" stroke="url(#${gaugeId})"
          stroke-width="${stroke}" stroke-linecap="round"
          stroke-dasharray="${circumference}" stroke-dashoffset="${circumference}"
          transform="rotate(-90 ${cx} ${cy})" data-target-offset="${offset}"/>
      </svg>
      <div class="score-gauge-label">
        <span class="score-gauge-value">0</span>
        ${label ? `<span class="score-gauge-caption">${escapeHtml(label)}</span>` : ""}
      </div>
    </div>`;
}

/** Call after inserting scoreGaugeHtml() into the DOM to animate the ring fill + number. */
function animateScoreGauge(container, value) {
  if (!container) return;
  const circle = container.querySelector(".gauge-fill");
  const numberEl = container.querySelector(".score-gauge-value");
  if (circle) {
    const target = parseFloat(circle.dataset.targetOffset);
    requestAnimationFrame(() => { circle.style.strokeDashoffset = String(target); });
  }
  if (numberEl) countUp(numberEl, value, { decimals: 0 });
}
