/* landing.js - types out an example system prompt in the hero console, line by line */

const CONSOLE_LINES = [
  { text: "You are a senior customer support specialist.", cls: "cm-role" },
  { text: "", cls: "" },
  { text: "## Context", cls: "cm-heading" },
  { text: "The user is a paying customer contacting support", cls: "" },
  { text: "about a delayed order.", cls: "" },
  { text: "", cls: "" },
  { text: "## Instructions", cls: "cm-heading" },
  { text: "- Acknowledge the issue in one sentence.", cls: "" },
  { text: "- Provide a clear resolution or next step.", cls: "" },
  { text: "- Keep tone warm, professional, no jargon.", cls: "" },
  { text: "", cls: "" },
  { text: "## Constraints", cls: "cm-heading" },
  { text: "- Do not promise refunds without approval.", cls: "cm-constraint" },
  { text: "- Never share internal order IDs.", cls: "cm-constraint" },
  { text: "", cls: "" },
  { text: "// Reliability: flag uncertainty, never guess.", cls: "cm-comment" },
];

function escapeHtml(str) {
  return str.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

async function typeConsole() {
  const body = document.getElementById("console-body");
  if (!body) return;
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (prefersReduced) {
    body.innerHTML = CONSOLE_LINES.map(l => `<div class="${l.cls}">${escapeHtml(l.text) || "&nbsp;"}</div>`).join("");
    return;
  }

  body.innerHTML = "";
  for (const line of CONSOLE_LINES) {
    const div = document.createElement("div");
    div.className = line.cls;
    body.appendChild(div);
    if (!line.text) { div.innerHTML = "&nbsp;"; await sleep(70); continue; }
    for (let i = 0; i < line.text.length; i++) {
      div.textContent = line.text.slice(0, i + 1);
      if (i % 3 === 0) await sleep(6);
    }
    await sleep(40);
  }
  const cursor = document.createElement("span");
  cursor.className = "cursor";
  body.lastChild.appendChild(cursor);
}

function sleep(ms) { return new Promise(res => setTimeout(res, ms)); }

function initScrollReveal() {
  const targets = document.querySelectorAll("[data-reveal]");
  if (!targets.length) return;
  if (!("IntersectionObserver" in window)) {
    targets.forEach(el => el.classList.add("revealed"));
    return;
  }
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry, i) => {
      if (entry.isIntersecting) {
        setTimeout(() => entry.target.classList.add("revealed"), i * 60);
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.15, rootMargin: "0px 0px -40px 0px" });
  targets.forEach(el => observer.observe(el));
}

const SUN_ICON_PATH = '<path d="M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10z"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/>';
const MOON_ICON_PATH = '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>';

function applyLandingTheme(theme) {
  document.body.classList.toggle("theme-light", theme === "light");
  const icon = document.getElementById("landing-theme-toggle-icon");
  if (icon) icon.innerHTML = theme === "light" ? SUN_ICON_PATH : MOON_ICON_PATH;
}

function initLandingThemeToggle() {
  const btn = document.getElementById("landing-theme-toggle");
  if (!btn) return;
  btn.addEventListener("click", () => {
    const next = document.body.classList.contains("theme-light") ? "dark" : "light";
    applyLandingTheme(next);
  });
  fetch("/api/settings").then(r => r.ok ? r.json() : null).then(s => { if (s) applyLandingTheme(s.theme); }).catch(() => {});
}

document.addEventListener("DOMContentLoaded", () => {
  typeConsole();
  initScrollReveal();
  initLandingThemeToggle();
});
