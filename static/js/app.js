/* app.js - AI Prompt Studio application shell logic */

const CATEGORIES = [
  "General", "Marketing", "Programming", "Education", "Translation", "Business",
  "Customer Support", "Research", "Writing", "RAG", "Function Calling",
  "Structured Output", "AI Agents", "Automation", "Workflow Design",
  "Social Media", "Email Writing", "Documentation",
];

const state = {
  view: "dashboard",
  libraryFavoriteOnly: false,
  detailPromptId: null,
  optFocusAreas: new Set(),
  testProvider: "openai",
  cmpProviders: new Set(["openai", "anthropic", "gemini"]),
};

// ---------------------------------------------------------------------------
// Navigation
// ---------------------------------------------------------------------------

const VIEW_TITLES = {
  dashboard: ["Dashboard", "Overview of your prompt engineering workspace"],
  library: ["Prompt Library", "Create, search, tag, and manage your prompts"],
  templates: ["Templates", "Ready-made prompt templates by use case"],
  generator: ["Generator", "Turn a goal into a structured, production-ready prompt"],
  optimizer: ["Optimizer", "Analyze and improve clarity, structure, and reliability"],
  evaluator: ["Evaluator", "Score prompt quality across five dimensions"],
  tester: ["Tester", "Run a prompt against a live model"],
  comparison: ["Comparison", "Compare outputs across OpenAI, Claude, and Gemini"],
  history: ["History", "Every generate, optimize, test, and compare run"],
  settings: ["Settings", "Provider configuration and preferences"],
  about: ["About", "About this project"],
};

function switchView(view) {
  state.view = view;
  document.querySelectorAll(".view").forEach(v => v.classList.add("view-hidden"));
  document.getElementById(`view-${view}`)?.classList.remove("view-hidden");
  document.querySelectorAll(".nav-item").forEach(n => n.classList.toggle("active", n.dataset.view === view));
  const [title, sub] = VIEW_TITLES[view] || [view, ""];
  document.getElementById("topbar-title").textContent = title;
  document.getElementById("topbar-sub").textContent = sub;
  window.scrollTo({ top: 0 });

  if (view === "dashboard") loadDashboard();
  if (view === "library") loadLibrary();
  if (view === "templates") loadTemplates();
  if (view === "history") loadHistory();
  if (view === "settings") loadSettings();
}

function initNav() {
  document.querySelectorAll(".nav-item[data-view]").forEach(item => {
    item.addEventListener("click", () => { switchView(item.dataset.view); closeMobileNav(); });
  });
  document.querySelectorAll("[data-view-link]").forEach(el => {
    el.addEventListener("click", () => { switchView(el.dataset.viewLink); closeMobileNav(); });
  });
  document.getElementById("topbar-new-prompt").addEventListener("click", () => openPromptModal());

  document.querySelectorAll("[data-quick-action]").forEach(card => {
    card.addEventListener("click", () => {
      const action = card.dataset.quickAction;
      if (action === "new-prompt") { openPromptModal(); return; }
      switchView(action);
    });
  });

  const toggle = document.getElementById("mobile-nav-toggle");
  const scrim = document.getElementById("sidebar-scrim");
  toggle?.addEventListener("click", () => {
    document.querySelector(".sidebar").classList.toggle("open");
    scrim.classList.toggle("open");
  });
  scrim?.addEventListener("click", closeMobileNav);
}

function closeMobileNav() {
  document.querySelector(".sidebar")?.classList.remove("open");
  document.getElementById("sidebar-scrim")?.classList.remove("open");
}

const SUN_ICON = '<path d="M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10z"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/>';
const MOON_ICON = '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>';

function setThemeIcon(theme) {
  document.querySelectorAll('[id$="theme-toggle-icon"]').forEach(icon => {
    icon.innerHTML = theme === "light" ? SUN_ICON : MOON_ICON;
  });
}

async function initThemeToggle() {
  const btn = document.getElementById("theme-toggle-btn");
  if (!btn) return;
  btn.addEventListener("click", async () => {
    const isLight = document.body.classList.contains("theme-light");
    const nextTheme = isLight ? "dark" : "light";
    applyTheme(nextTheme);
    document.querySelectorAll("#settings-theme-group .toggle-chip").forEach(c => c.classList.toggle("active", c.dataset.val === nextTheme));
    try { await API.put("/api/settings", { theme: nextTheme }); } catch (err) { /* non-fatal */ }
  });
}

function populateCategorySelects() {
  document.querySelectorAll(".category-select-target, #gen-category, #pm-category").forEach(sel => {
    sel.innerHTML = CATEGORIES.map(c => `<option value="${c}">${c}</option>`).join("");
  });
  const filterSel = document.getElementById("lib-category-filter");
  filterSel.innerHTML = `<option value="All">All Categories</option>` + CATEGORIES.map(c => `<option value="${c}">${c}</option>`).join("");
  const tplFilterSel = document.getElementById("tpl-category-filter");
  tplFilterSel.innerHTML = `<option value="All">All Categories</option>` + CATEGORIES.map(c => `<option value="${c}">${c}</option>`).join("");
}

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------

async function loadDashboard() {
  const grid = document.getElementById("dashboard-stats");
  grid.innerHTML = Array(4).fill('<div class="card stat-card"><div class="skeleton" style="height:44px;"></div></div>').join("");
  try {
    const s = await API.get("/api/dashboard/stats");
    grid.innerHTML = `
      <div class="card stat-card"><div class="stat-value" id="stat-prompts">0</div><div class="stat-label">Prompts</div></div>
      <div class="card stat-card"><div class="stat-value" id="stat-templates">0</div><div class="stat-label">Templates</div></div>
      <div class="card stat-card"><div class="stat-value grad" id="stat-runs">0</div><div class="stat-label">Model Runs</div></div>
      <div class="card stat-card"><div class="stat-value" id="stat-spend">$0.0000</div><div class="stat-label">Est. Spend</div></div>
    `;
    countUp(document.getElementById("stat-prompts"), s.total_prompts);
    countUp(document.getElementById("stat-templates"), s.total_templates);
    countUp(document.getElementById("stat-runs"), s.total_tests);
    countUp(document.getElementById("stat-spend"), s.total_cost_estimate, { decimals: 4, prefix: "$" });

    const rp = document.getElementById("dashboard-recent-prompts");
    rp.innerHTML = s.recent_prompts.length ? s.recent_prompts.map(promptCardHtml).join("") :
      `<div class="empty-state">
         <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/></svg>
         <h4>No prompts yet</h4>
         <p>Generate your first one from the AI Generator, or start from a template.</p>
         <button class="btn primary sm" id="dashboard-empty-cta" style="margin-top:14px;">+ New Prompt</button>
       </div>`;
    attachPromptCardEvents(rp);
    document.getElementById("dashboard-empty-cta")?.addEventListener("click", () => switchView("generator"));

    const act = document.getElementById("dashboard-activity");
    act.innerHTML = s.recent_history.length ? `<ul>` + s.recent_history.map(h => `
      <li style="display:flex;justify-content:space-between;gap:10px;padding:10px 0;border-bottom:1px solid var(--border-soft);font-size:13px;">
        <span><span class="badge accent" style="margin-right:8px;">${escapeHtml(h.action)}</span>${escapeHtml((h.output_text || h.input_text || "").slice(0, 60))}${(h.output_text||"").length>60?"...":""}</span>
        <span style="color:var(--text-muted);flex-shrink:0;">${timeAgo(h.created_at)}</span>
      </li>`).join("") + `</ul>` : `<p style="color:var(--text-muted);font-size:13px;">No activity yet - try the Generator or Tester.</p>`;

    const cats = document.getElementById("dashboard-categories");
    const entries = Object.entries(s.categories).sort((a, b) => b[1] - a[1]);
    const max = Math.max(1, ...entries.map(e => e[1]));
    cats.innerHTML = entries.length ? entries.map(([cat, count]) => `
      <div class="score-bar-row" style="grid-template-columns:160px 1fr 30px;margin-bottom:10px;">
        <span>${escapeHtml(cat)}</span>
        <div class="score-bar-track"><div class="score-bar-fill" data-target-width="${(count/max)*100}" style="width:0%"></div></div>
        <span style="text-align:right;color:var(--text-muted);">${count}</span>
      </div>`).join("") : `<p style="color:var(--text-muted);font-size:13px;">No prompts categorized yet.</p>`;
    animateScoreBars(cats);

    updateProviderStatus(s.providers);
  } catch (err) {
    grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1;"><h4>Couldn't load dashboard</h4><p>${escapeHtml(err.message)}</p></div>`;
  }
}

function updateProviderStatus(providers) {
  const block = document.getElementById("provider-status-block");
  const rows = Object.entries(providers).map(([name, on]) =>
    `<div><span class="provider-dot ${on ? "on" : "off"}"></span>${name.charAt(0).toUpperCase()+name.slice(1)} ${on ? "connected" : "not configured"}</div>`
  ).join("");
  block.innerHTML = rows;
}

// ---------------------------------------------------------------------------
// Prompt Library
// ---------------------------------------------------------------------------

function promptCardHtml(p) {
  const tags = (p.tags || []).slice(0, 4).map(t => `<span class="tag-pill">${escapeHtml(t)}</span>`).join("");
  const snippet = (p.system_prompt || p.user_prompt || "No content yet.").replace(/\n/g, " ");
  return `
    <div class="card prompt-card" data-id="${p.id}">
      <div class="pc-top">
        <div>
          <h4>${escapeHtml(p.title)}</h4>
          <div class="pc-meta">${escapeHtml(p.category)} . updated ${timeAgo(p.updated_at)}</div>
        </div>
        <button class="icon-btn star-btn ${p.favorite ? "active" : ""}" data-fav-id="${p.id}" data-fav="${p.favorite}" title="Favorite">${p.favorite ? "★" : "☆"}</button>
      </div>
      <div class="pc-snippet">${escapeHtml(snippet)}</div>
      <div class="pc-tags">${tags}</div>
    </div>`;
}

function attachPromptCardEvents(container) {
  container.querySelectorAll(".prompt-card").forEach(card => {
    card.addEventListener("click", (e) => {
      if (e.target.closest(".star-btn")) return;
      openPromptDetail(card.dataset.id);
    });
  });
  container.querySelectorAll(".star-btn").forEach(btn => {
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const id = btn.dataset.favId;
      const current = btn.dataset.fav === "true";
      try {
        await API.put(`/api/prompts/${id}`, { favorite: !current });
        toast(!current ? "Added to favorites" : "Removed from favorites", "success");
        if (state.view === "library") loadLibrary(); else loadDashboard();
      } catch (err) { toast(err.message, "error"); }
    });
  });
}

async function loadLibrary() {
  const grid = document.getElementById("lib-grid");
  grid.innerHTML = Array(6).fill('<div class="card"><div class="skeleton" style="height:110px;"></div></div>').join("");
  const params = new URLSearchParams();
  const search = document.getElementById("lib-search").value.trim();
  const category = document.getElementById("lib-category-filter").value;
  const sort = document.getElementById("lib-sort").value;
  if (search) params.set("search", search);
  if (category && category !== "All") params.set("category", category);
  if (state.libraryFavoriteOnly) params.set("favorite", "true");
  params.set("sort", sort);

  try {
    const prompts = await API.get(`/api/prompts?${params.toString()}`);
    grid.innerHTML = prompts.length ? prompts.map(promptCardHtml).join("") :
      `<div class="empty-state" style="grid-column:1/-1;">
         <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
         <h4>No prompts found</h4><p>Try a different search, or create a new prompt to get started.</p>
       </div>`;
    attachPromptCardEvents(grid);
  } catch (err) {
    grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1;"><h4>Error loading library</h4><p>${escapeHtml(err.message)}</p></div>`;
  }
}

function initLibrary() {
  document.getElementById("lib-search").addEventListener("input", debounce(loadLibrary, 350));
  document.getElementById("lib-category-filter").addEventListener("change", loadLibrary);
  document.getElementById("lib-sort").addEventListener("change", loadLibrary);
  document.getElementById("lib-favorite-filter").addEventListener("click", (e) => {
    state.libraryFavoriteOnly = !state.libraryFavoriteOnly;
    e.target.classList.toggle("active", state.libraryFavoriteOnly);
    e.target.textContent = state.libraryFavoriteOnly ? "★ Favorites" : "☆ Favorites";
    loadLibrary();
  });
  document.getElementById("lib-import-btn").addEventListener("click", () => document.getElementById("lib-import-file").click());
  document.getElementById("lib-import-file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const text = await file.text();
      const data = JSON.parse(text);
      await API.post("/api/prompts/import", data);
      toast("Prompt imported", "success");
      loadLibrary();
    } catch (err) { toast(`Import failed: ${err.message}`, "error"); }
    e.target.value = "";
  });
}

// ---------------------------------------------------------------------------
// Prompt Create/Edit Modal
// ---------------------------------------------------------------------------

function openPromptModal(prompt = null) {
  document.getElementById("prompt-modal-title").textContent = prompt ? "Edit Prompt" : "New Prompt";
  document.getElementById("pm-id").value = prompt ? prompt.id : "";
  document.getElementById("pm-title").value = prompt ? prompt.title : "";
  document.getElementById("pm-category").value = prompt ? prompt.category : "General";
  document.getElementById("pm-target-model").value = prompt ? prompt.target_model : "";
  document.getElementById("pm-tags").value = prompt ? (prompt.tags || []).join(", ") : "";
  document.getElementById("pm-system").value = prompt ? prompt.system_prompt : "";
  document.getElementById("pm-user").value = prompt ? prompt.user_prompt : "";
  document.getElementById("pm-notes").value = prompt ? prompt.notes : "";
  document.getElementById("prompt-modal-backdrop").classList.remove("view-hidden");
}

function closePromptModal() {
  document.getElementById("prompt-modal-backdrop").classList.add("view-hidden");
}

async function savePromptModal() {
  const id = document.getElementById("pm-id").value;
  const title = document.getElementById("pm-title").value.trim();
  if (!title) { toast("Title is required", "error"); return; }
  const payload = {
    title,
    category: document.getElementById("pm-category").value,
    target_model: document.getElementById("pm-target-model").value.trim(),
    tags: document.getElementById("pm-tags").value.split(",").map(t => t.trim()).filter(Boolean),
    system_prompt: document.getElementById("pm-system").value,
    user_prompt: document.getElementById("pm-user").value,
    notes: document.getElementById("pm-notes").value,
  };
  try {
    if (id) {
      await API.put(`/api/prompts/${id}`, payload);
      toast("Prompt updated", "success");
    } else {
      await API.post("/api/prompts", payload);
      toast("Prompt created", "success");
    }
    closePromptModal();
    if (state.view === "library") loadLibrary();
    if (state.view === "dashboard") loadDashboard();
  } catch (err) { toast(err.message, "error"); }
}

function initPromptModal() {
  document.getElementById("pm-cancel").addEventListener("click", closePromptModal);
  document.getElementById("pm-save").addEventListener("click", savePromptModal);
  document.getElementById("prompt-modal-backdrop").addEventListener("click", (e) => {
    if (e.target.id === "prompt-modal-backdrop") closePromptModal();
  });
}

// ---------------------------------------------------------------------------
// Prompt Detail Modal
// ---------------------------------------------------------------------------

let currentDetailPrompt = null;

async function openPromptDetail(id) {
  state.detailPromptId = id;
  const backdrop = document.getElementById("detail-modal-backdrop");
  backdrop.classList.remove("view-hidden");
  document.getElementById("detail-title").textContent = "Loading...";
  try {
    const p = await API.get(`/api/prompts/${id}`);
    currentDetailPrompt = p;
    document.getElementById("detail-title").textContent = p.title;
    document.getElementById("detail-meta").innerHTML = `
      <span class="badge accent">${escapeHtml(p.category)}</span>
      ${(p.tags || []).map(t => `<span class="tag-pill" style="margin-left:6px;">${escapeHtml(t)}</span>`).join("")}
      <span style="color:var(--text-muted);font-size:12px;margin-left:8px;">v${p.version_count} . updated ${timeAgo(p.updated_at)}</span>`;
    document.getElementById("detail-system").value = p.system_prompt;
    document.getElementById("detail-user").value = p.user_prompt;
    document.getElementById("detail-notes").textContent = p.notes || "No notes.";
    switchDetailTab("content");
  } catch (err) {
    toast(err.message, "error");
    backdrop.classList.add("view-hidden");
  }
}

function closePromptDetail() {
  document.getElementById("detail-modal-backdrop").classList.add("view-hidden");
  currentDetailPrompt = null;
}

function switchDetailTab(tab) {
  document.querySelectorAll("#detail-tabs .tab").forEach(t => t.classList.toggle("active", t.dataset.tab === tab));
  ["content", "versions", "export"].forEach(t => {
    document.getElementById(`detail-tab-${t}`).classList.toggle("view-hidden", t !== tab);
  });
  if (tab === "versions" && currentDetailPrompt) loadVersions(currentDetailPrompt.id);
}

async function loadVersions(promptId) {
  const el = document.getElementById("detail-tab-versions");
  el.innerHTML = `<div class="skeleton" style="height:60px;"></div>`;
  try {
    const versions = await API.get(`/api/prompts/${promptId}/versions`);
    el.innerHTML = versions.length ? versions.map(v => `
      <div style="padding:10px 0;border-bottom:1px solid var(--border-soft);">
        <div style="display:flex;justify-content:space-between;font-size:13px;">
          <b>v${v.version_number}</b><span style="color:var(--text-muted);">${timeAgo(v.created_at)}</span>
        </div>
        <div style="font-size:12.5px;color:var(--text-secondary);margin-top:3px;">${escapeHtml(v.notes || "-")} . by ${escapeHtml(v.author)}</div>
      </div>`).join("") : `<p style="color:var(--text-muted);font-size:13px;">No version history.</p>`;
  } catch (err) {
    el.innerHTML = `<p style="color:var(--danger);font-size:13px;">${escapeHtml(err.message)}</p>`;
  }
}

function initPromptDetail() {
  document.getElementById("detail-close").addEventListener("click", closePromptDetail);
  document.getElementById("detail-modal-backdrop").addEventListener("click", (e) => {
    if (e.target.id === "detail-modal-backdrop") closePromptDetail();
  });
  document.querySelectorAll("#detail-tabs .tab").forEach(t => t.addEventListener("click", () => switchDetailTab(t.dataset.tab)));

  document.getElementById("detail-edit-btn").addEventListener("click", () => {
    if (!currentDetailPrompt) return;
    closePromptDetail();
    openPromptModal(currentDetailPrompt);
  });
  document.getElementById("detail-duplicate-btn").addEventListener("click", async () => {
    if (!currentDetailPrompt) return;
    try {
      await API.post(`/api/prompts/${currentDetailPrompt.id}/duplicate`);
      toast("Prompt duplicated", "success");
      closePromptDetail();
      if (state.view === "library") loadLibrary();
    } catch (err) { toast(err.message, "error"); }
  });
  document.getElementById("detail-delete-btn").addEventListener("click", async () => {
    if (!currentDetailPrompt) return;
    if (!confirm(`Delete "${currentDetailPrompt.title}"? This cannot be undone.`)) return;
    try {
      await API.del(`/api/prompts/${currentDetailPrompt.id}`);
      toast("Prompt deleted", "success");
      closePromptDetail();
      if (state.view === "library") loadLibrary(); else loadDashboard();
    } catch (err) { toast(err.message, "error"); }
  });
  document.getElementById("detail-use-optimizer").addEventListener("click", () => {
    if (!currentDetailPrompt) return;
    document.getElementById("opt-system").value = currentDetailPrompt.system_prompt;
    document.getElementById("opt-user").value = currentDetailPrompt.user_prompt;
    closePromptDetail();
    switchView("optimizer");
  });
  document.getElementById("detail-use-tester").addEventListener("click", () => {
    if (!currentDetailPrompt) return;
    document.getElementById("test-system").value = currentDetailPrompt.system_prompt;
    document.getElementById("test-user").value = currentDetailPrompt.user_prompt;
    closePromptDetail();
    switchView("tester");
  });
  document.querySelectorAll("[data-export]").forEach(btn => {
    btn.addEventListener("click", () => {
      if (!currentDetailPrompt) return;
      window.open(`/api/prompts/${currentDetailPrompt.id}/export?format=${btn.dataset.export}`, "_blank");
    });
  });
}

// ---------------------------------------------------------------------------
// Templates
// ---------------------------------------------------------------------------

function templateCardHtml(t) {
  return `
    <div class="card" data-tpl-id="${t.id}">
      <div class="pc-top">
        <div><h4>${escapeHtml(t.name)}</h4><div class="pc-meta">${escapeHtml(t.category)}</div></div>
        ${t.is_builtin ? '<span class="badge">Built-in</span>' : '<span class="badge accent">Custom</span>'}
      </div>
      <p style="font-size:13px;color:var(--text-secondary);margin:8px 0 14px;">${escapeHtml(t.description)}</p>
      <button class="btn sm primary use-template-btn" data-tpl-id="${t.id}" style="width:100%;justify-content:center;">Use Template</button>
    </div>`;
}

async function loadTemplates() {
  const grid = document.getElementById("tpl-grid");
  grid.innerHTML = Array(6).fill('<div class="card"><div class="skeleton" style="height:110px;"></div></div>').join("");
  const params = new URLSearchParams();
  const search = document.getElementById("tpl-search").value.trim();
  const category = document.getElementById("tpl-category-filter").value;
  if (search) params.set("search", search);
  if (category && category !== "All") params.set("category", category);
  try {
    const templates = await API.get(`/api/templates?${params.toString()}`);
    grid.innerHTML = templates.length ? templates.map(templateCardHtml).join("") :
      `<div class="empty-state" style="grid-column:1/-1;"><h4>No templates found</h4><p>Try a different search or category.</p></div>`;
    grid.querySelectorAll(".use-template-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        try {
          const prompt = await API.post(`/api/templates/${btn.dataset.tplId}/use`);
          toast(`"${prompt.title}" added to your library`, "success");
          switchView("library");
        } catch (err) { toast(err.message, "error"); }
      });
    });
  } catch (err) {
    grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1;"><h4>Error loading templates</h4><p>${escapeHtml(err.message)}</p></div>`;
  }
}

function initTemplates() {
  document.getElementById("tpl-search").addEventListener("input", debounce(loadTemplates, 350));
  document.getElementById("tpl-category-filter").addEventListener("change", loadTemplates);
}

// ---------------------------------------------------------------------------
// Generator
// ---------------------------------------------------------------------------

let lastGenerated = null;

function initGenerator() {
  document.getElementById("gen-submit").addEventListener("click", async () => {
    const goal = document.getElementById("gen-goal").value.trim();
    if (!goal) { toast("Please enter a goal", "error"); return; }
    const btn = document.getElementById("gen-submit");
    btn.disabled = true; btn.innerHTML = `<div class="spinner"></div> Generating...`;
    try {
      const payload = {
        goal,
        task_description: document.getElementById("gen-task").value.trim(),
        target_audience: document.getElementById("gen-audience").value.trim(),
        expected_output: document.getElementById("gen-output").value.trim(),
        complexity: document.getElementById("gen-complexity").value,
        prompt_type: document.getElementById("gen-type").value,
        category: document.getElementById("gen-category").value,
        save: false,
      };
      const result = await API.post("/api/generate", payload);
      lastGenerated = { ...result, ...payload };
      document.getElementById("gen-out-system").value = result.system_prompt;
      document.getElementById("gen-out-user").value = result.user_prompt;
      document.getElementById("gen-out-notes").textContent = result.notes;
      document.getElementById("gen-result-card").style.display = "block";
      document.getElementById("gen-empty-state").style.display = "none";
      toast("Prompt generated", "success");
    } catch (err) { toast(err.message, "error"); }
    finally { btn.disabled = false; btn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l2.4 6.6L21 11l-6.6 2.4L12 20l-2.4-6.6L3 11l6.6-2.4z"/></svg> Generate Prompt`; }
  });

  document.getElementById("gen-copy-btn").addEventListener("click", () => {
    copyToClipboard(document.getElementById("gen-out-system").value + "\n\n" + document.getElementById("gen-out-user").value);
  });

  document.getElementById("gen-save-btn").addEventListener("click", async () => {
    if (!lastGenerated) return;
    try {
      await API.post("/api/prompts", {
        title: lastGenerated.goal.slice(0, 80),
        category: lastGenerated.category,
        tags: [lastGenerated.prompt_type.toLowerCase().replace(/\s+/g, "-")],
        system_prompt: document.getElementById("gen-out-system").value,
        user_prompt: document.getElementById("gen-out-user").value,
        notes: lastGenerated.notes,
      });
      toast("Saved to library", "success");
    } catch (err) { toast(err.message, "error"); }
  });
}

// ---------------------------------------------------------------------------
// Optimizer
// ---------------------------------------------------------------------------

let lastOptimized = null;

function initOptimizer() {
  document.querySelectorAll("#opt-focus-group .toggle-chip").forEach(chip => {
    chip.addEventListener("click", () => {
      chip.classList.toggle("active");
      if (chip.classList.contains("active")) state.optFocusAreas.add(chip.dataset.val);
      else state.optFocusAreas.delete(chip.dataset.val);
    });
  });

  document.getElementById("opt-submit").addEventListener("click", async () => {
    const system_prompt = document.getElementById("opt-system").value;
    const user_prompt = document.getElementById("opt-user").value;
    if (!system_prompt.trim() && !user_prompt.trim()) { toast("Paste a prompt to optimize", "error"); return; }
    const btn = document.getElementById("opt-submit");
    btn.disabled = true; btn.innerHTML = `<div class="spinner"></div> Optimizing...`;
    try {
      const result = await API.post("/api/optimize", {
        system_prompt, user_prompt, focus_areas: Array.from(state.optFocusAreas),
      });
      lastOptimized = result;
      const beforeWrap = document.getElementById("opt-before-gauge");
      const afterWrap = document.getElementById("opt-after-gauge");
      beforeWrap.innerHTML = scoreGaugeHtml(result.before_score, { size: 96, stroke: 8, label: "Before", id: "opt-before" });
      afterWrap.innerHTML = scoreGaugeHtml(result.after_score, { size: 96, stroke: 8, label: "After", id: "opt-after" });
      animateScoreGauge(beforeWrap, result.before_score);
      animateScoreGauge(afterWrap, result.after_score);
      const delta = result.after_score - result.before_score;
      const deltaBadge = document.getElementById("opt-delta-badge");
      deltaBadge.textContent = delta >= 0 ? `+${delta.toFixed(1)} points` : `${delta.toFixed(1)} points`;
      deltaBadge.className = `badge ${delta >= 0 ? "success" : "danger"}`;
      document.getElementById("opt-changes-list").innerHTML = result.summary_of_changes.map(c => `<div>✓ ${escapeHtml(c)}</div>`).join("");
      document.getElementById("opt-out-system").value = result.optimized_system_prompt;
      document.getElementById("opt-out-user").value = result.optimized_user_prompt;
      document.getElementById("opt-result-card").style.display = "block";
      document.getElementById("opt-output-card").style.display = "block";
      document.getElementById("opt-empty-state").style.display = "none";
      toast("Optimization complete", "success");
    } catch (err) { toast(err.message, "error"); }
    finally { btn.disabled = false; btn.textContent = "Optimize Prompt"; }
  });

  document.getElementById("opt-copy-btn").addEventListener("click", () => {
    copyToClipboard(document.getElementById("opt-out-system").value + "\n\n" + document.getElementById("opt-out-user").value);
  });

  document.getElementById("opt-save-btn").addEventListener("click", async () => {
    if (!lastOptimized) return;
    try {
      await API.post("/api/prompts", {
        title: "Optimized Prompt " + new Date().toLocaleDateString(),
        category: "General",
        tags: ["optimized"],
        system_prompt: document.getElementById("opt-out-system").value,
        user_prompt: document.getElementById("opt-out-user").value,
        notes: `Optimized from score ${lastOptimized.before_score} to ${lastOptimized.after_score}.`,
      });
      toast("Saved to library", "success");
    } catch (err) { toast(err.message, "error"); }
  });
}

// ---------------------------------------------------------------------------
// Evaluator
// ---------------------------------------------------------------------------

function scoreBarRow(label, value) {
  return `<div class="score-bar-row">
    <span>${label}</span>
    <div class="score-bar-track"><div class="score-bar-fill" data-target-width="${value}" style="width:0%"></div></div>
    <span style="text-align:right;">${value}</span>
  </div>`;
}

/** Kicks off the width transition for every .score-bar-fill inside `container`. */
function animateScoreBars(container) {
  if (!container) return;
  requestAnimationFrame(() => {
    container.querySelectorAll(".score-bar-fill").forEach(bar => {
      bar.style.width = `${bar.dataset.targetWidth}%`;
    });
  });
}

function initEvaluator() {
  document.getElementById("eval-submit").addEventListener("click", async () => {
    const system_prompt = document.getElementById("eval-system").value;
    const user_prompt = document.getElementById("eval-user").value;
    if (!system_prompt.trim() && !user_prompt.trim()) { toast("Paste a prompt to evaluate", "error"); return; }
    const btn = document.getElementById("eval-submit");
    btn.disabled = true; btn.innerHTML = `<div class="spinner"></div> Evaluating...`;
    try {
      const r = await API.post("/api/evaluate", { system_prompt, user_prompt });
      const gaugeWrap = document.getElementById("eval-gauge-wrap");
      gaugeWrap.innerHTML = scoreGaugeHtml(r.overall_score, { label: "Overall", id: "eval-gauge" });
      animateScoreGauge(gaugeWrap, r.overall_score);
      document.getElementById("eval-score-bars").innerHTML = [
        scoreBarRow("Clarity", r.clarity), scoreBarRow("Completeness", r.completeness),
        scoreBarRow("Specificity", r.specificity), scoreBarRow("Context Quality", r.context_quality),
        scoreBarRow("Reliability", r.reliability),
      ].join("");
      animateScoreBars(document.getElementById("eval-score-bars"));
      document.getElementById("eval-feedback-text").textContent = r.feedback;
      document.getElementById("eval-result-card").style.display = "block";
      document.getElementById("eval-feedback-card").style.display = "block";
      document.getElementById("eval-empty-state").style.display = "none";
      toast("Evaluation complete", "success");
    } catch (err) { toast(err.message, "error"); }
    finally { btn.disabled = false; btn.textContent = "Evaluate Prompt"; }
  });
}

// ---------------------------------------------------------------------------
// Tester
// ---------------------------------------------------------------------------

function initTester() {
  document.querySelectorAll("#test-provider-group .toggle-chip").forEach(chip => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#test-provider-group .toggle-chip").forEach(c => c.classList.remove("active"));
      chip.classList.add("active");
      state.testProvider = chip.dataset.val;
    });
  });
  const tempSlider = document.getElementById("test-temp");
  tempSlider.addEventListener("input", () => { document.getElementById("test-temp-val").textContent = tempSlider.value; });

  document.getElementById("test-submit").addEventListener("click", async () => {
    const user_prompt = document.getElementById("test-user").value.trim();
    if (!user_prompt) { toast("Enter a user prompt", "error"); return; }
    const btn = document.getElementById("test-submit");
    btn.disabled = true; btn.innerHTML = `<div class="spinner"></div> Running...`;
    try {
      const r = await API.post("/api/test", {
        provider: state.testProvider,
        system_prompt: document.getElementById("test-system").value,
        user_prompt,
        temperature: parseFloat(tempSlider.value),
        max_tokens: parseInt(document.getElementById("test-max-tokens").value || "1024", 10),
      });
      document.getElementById("test-result-title").textContent = `Response - ${r.provider} (${r.model})`;
      document.getElementById("test-metrics").innerHTML = `
        <span>⏱ ${r.latency_ms}ms</span>
        <span>↑ ${r.tokens_input} in / ↓ ${r.tokens_output} out</span>
        <span>$${r.cost_estimate.toFixed(6)}</span>`;
      document.getElementById("test-output").textContent = r.error ? `⚠ ${r.error}` : r.output;
      document.getElementById("test-result-card").style.display = "block";
      document.getElementById("test-empty-state").style.display = "none";
      if (r.error) toast(r.error, "error"); else toast("Test complete", "success");
    } catch (err) { toast(err.message, "error"); }
    finally { btn.disabled = false; btn.textContent = "Run Test"; }
  });

  document.getElementById("test-copy-btn").addEventListener("click", () => {
    copyToClipboard(document.getElementById("test-output").textContent);
  });
}

// ---------------------------------------------------------------------------
// Comparison
// ---------------------------------------------------------------------------

const PROVIDER_LABELS = { openai: "OpenAI", anthropic: "Claude", gemini: "Gemini" };

function initComparison() {
  document.querySelectorAll("#cmp-provider-group .toggle-chip").forEach(chip => {
    chip.addEventListener("click", () => {
      chip.classList.toggle("active");
      if (chip.classList.contains("active")) state.cmpProviders.add(chip.dataset.val);
      else state.cmpProviders.delete(chip.dataset.val);
    });
  });

  document.getElementById("cmp-submit").addEventListener("click", async () => {
    const user_prompt = document.getElementById("cmp-user").value.trim();
    if (!user_prompt) { toast("Enter a user prompt", "error"); return; }
    if (state.cmpProviders.size === 0) { toast("Select at least one provider", "error"); return; }
    const btn = document.getElementById("cmp-submit");
    btn.disabled = true; btn.innerHTML = `<div class="spinner"></div> Comparing...`;
    const results = document.getElementById("cmp-results");
    results.innerHTML = Array.from(state.cmpProviders).map(() => '<div class="card"><div class="skeleton" style="height:180px;"></div></div>').join("");
    try {
      const r = await API.post("/api/compare", {
        providers: Array.from(state.cmpProviders),
        system_prompt: document.getElementById("cmp-system").value,
        user_prompt,
      });
      results.innerHTML = r.results.map(res => `
        <div class="card compare-col">
          <h4>${PROVIDER_LABELS[res.provider] || res.provider} <span class="badge" style="margin-left:auto;">${escapeHtml(res.model)}</span></h4>
          <div class="metrics">
            <span>⏱ ${res.latency_ms}ms</span>
            <span>↑${res.tokens_input}/↓${res.tokens_output}</span>
            <span>$${res.cost_estimate.toFixed(6)}</span>
            <span class="badge success">Quality ${res.quality_score}</span>
          </div>
          <div class="output-box">${res.error ? "⚠ " + escapeHtml(res.error) : escapeHtml(res.output)}</div>
        </div>`).join("");
      toast("Comparison complete", "success");
    } catch (err) {
      results.innerHTML = `<div class="empty-state" style="grid-column:1/-1;"><h4>Comparison failed</h4><p>${escapeHtml(err.message)}</p></div>`;
    } finally { btn.disabled = false; btn.textContent = "Compare Models"; }
  });
}

// ---------------------------------------------------------------------------
// History
// ---------------------------------------------------------------------------

async function loadHistory() {
  const tbody = document.getElementById("hist-tbody");
  tbody.innerHTML = `<tr><td colspan="8"><div class="skeleton" style="height:20px;"></div></td></tr>`;
  const action = document.getElementById("hist-action-filter").value;
  const params = new URLSearchParams();
  if (action) params.set("action", action);
  try {
    const rows = await API.get(`/api/history?${params.toString()}`);
    tbody.innerHTML = rows.length ? rows.map(h => `
      <tr>
        <td><span class="badge accent">${escapeHtml(h.action)}</span></td>
        <td>${escapeHtml(h.provider || "-")} ${h.model ? `<span style="color:var(--text-muted)">/ ${escapeHtml(h.model)}</span>` : ""}</td>
        <td style="max-width:320px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escapeHtml((h.output_text || h.input_text || "").slice(0, 90))}</td>
        <td>${h.tokens_input + h.tokens_output || "-"}</td>
        <td>${h.cost_estimate ? "$" + h.cost_estimate.toFixed(6) : "-"}</td>
        <td>${h.latency_ms ? h.latency_ms + "ms" : "-"}</td>
        <td style="color:var(--text-muted);">${timeAgo(h.created_at)}</td>
        <td><button class="icon-btn hist-del-btn" data-id="${h.id}">✕</button></td>
      </tr>`).join("") : `<tr><td colspan="8"><div class="empty-state"><h4>No history yet</h4><p>Generate, optimize, test, or compare a prompt to see it logged here.</p></div></td></tr>`;
    tbody.querySelectorAll(".hist-del-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        try { await API.del(`/api/history/${btn.dataset.id}`); loadHistory(); }
        catch (err) { toast(err.message, "error"); }
      });
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="8">${escapeHtml(err.message)}</td></tr>`;
  }
}

function initHistory() {
  document.getElementById("hist-action-filter").addEventListener("change", loadHistory);
  document.getElementById("hist-clear-btn").addEventListener("click", async () => {
    if (!confirm("Clear all history? This cannot be undone.")) return;
    try { await API.del("/api/history"); toast("History cleared", "success"); loadHistory(); }
    catch (err) { toast(err.message, "error"); }
  });
}

// ---------------------------------------------------------------------------
// Settings
// ---------------------------------------------------------------------------

async function loadSettings() {
  try {
    const s = await API.get("/api/settings");
    const providers = document.getElementById("settings-providers");
    providers.innerHTML = ["openai", "anthropic", "gemini"].map(p => {
      const on = s[`${p}_configured`];
      return `<div class="card" style="display:flex;justify-content:space-between;align-items:center;padding:14px 16px;">
        <span><span class="provider-dot ${on ? "on" : "off"}"></span>${PROVIDER_LABELS[p]}</span>
        <span class="badge ${on ? "success" : ""}">${on ? "Configured" : "Not configured"}</span>
      </div>`;
    }).join("");
    document.getElementById("settings-default-provider").value = s.default_provider;
    document.querySelectorAll("#settings-theme-group .toggle-chip").forEach(c => c.classList.toggle("active", c.dataset.val === s.theme));
    applyTheme(s.theme);
  } catch (err) { toast(err.message, "error"); }
}

function applyTheme(theme) {
  document.body.classList.toggle("theme-light", theme === "light");
  setThemeIcon(theme);
}

function initSettings() {
  document.querySelectorAll("#settings-theme-group .toggle-chip").forEach(chip => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#settings-theme-group .toggle-chip").forEach(c => c.classList.remove("active"));
      chip.classList.add("active");
      applyTheme(chip.dataset.val);
    });
  });
  document.getElementById("settings-save-btn").addEventListener("click", async () => {
    const theme = document.querySelector("#settings-theme-group .toggle-chip.active")?.dataset.val || "dark";
    const default_provider = document.getElementById("settings-default-provider").value;
    try {
      await API.put("/api/settings", { theme, default_provider });
      toast("Preferences saved", "success");
    } catch (err) { toast(err.message, "error"); }
  });
}

// ---------------------------------------------------------------------------
// Init
// ---------------------------------------------------------------------------

document.addEventListener("DOMContentLoaded", async () => {
  populateCategorySelects();
  initNav();
  initThemeToggle();
  initPromptModal();
  initPromptDetail();
  initLibrary();
  initTemplates();
  initGenerator();
  initOptimizer();
  initEvaluator();
  initTester();
  initComparison();
  initHistory();
  initSettings();
  try {
    const s = await API.get("/api/settings");
    applyTheme(s.theme);
    updateProviderStatus({ openai: s.openai_configured, anthropic: s.anthropic_configured, gemini: s.gemini_configured });
  } catch (err) { setThemeIcon("dark"); }
  switchView("dashboard");
});
