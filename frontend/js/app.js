const state = {
  csrfToken: localStorage.getItem("ayaka_csrf") || "",
  chatHistory: [],
};

const icons = () => {
  if (window.lucide && typeof window.lucide.createIcons === "function") {
    window.lucide.createIcons();
  }
};

const applyTheme = (theme) => {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("ayaka_theme", theme);
  const button = document.querySelector("[data-theme-toggle]");
  if (button) {
    button.setAttribute("aria-label", theme === "dark" ? "Switch to light mode" : "Switch to dark mode");
    button.textContent = theme === "dark" ? "Light Mode" : "Dark Mode";
  }
};

const getTheme = () => localStorage.getItem("ayaka_theme") || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");

const toast = (message, type = "success") => {
  const region = document.querySelector("[data-toast-region]") || document.body.appendChild(Object.assign(document.createElement("div"), { className: "toast-region", dataset: { toastRegion: "" } }));
  const item = document.createElement("div");
  item.className = `toast toast-${type}`;
  item.textContent = message;
  region.appendChild(item);
  window.setTimeout(() => item.remove(), 4200);
};

const confirmAction = (message) => window.confirm(message);

const copyText = async (text) => {
  try {
    await navigator.clipboard.writeText(text);
    toast("Copied to clipboard");
  } catch {
    toast("Unable to copy", "error");
  }
};

const setBusy = (button, busy, label) => {
  if (!button) return;
  button.disabled = busy;
  button.setAttribute("aria-busy", String(busy));
  if (label) button.textContent = busy ? "Loading..." : label;
};

const jsonHighlight = (value) => {
  const json = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  return json
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g, (match) => {
      let cls = "json-number";
      if (/^"/.test(match)) cls = /:$/.test(match) ? "json-key" : "json-string";
      else if (/true|false/.test(match)) cls = "json-boolean";
      else if (/null/.test(match)) cls = "json-null";
      return `<span class="${cls}">${match}</span>`;
    });
};

const renderJson = (container, value) => {
  if (!container) return;
  container.innerHTML = `<pre class="json-viewer"><code>${jsonHighlight(value)}</code></pre>`;
};

const escapeText = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

const renderEmpty = (container, message = "No data available") => {
  if (!container) return;
  container.innerHTML = `<div class="empty-state"><strong>${escapeText(message)}</strong><span>Try adjusting filters or checking backend configuration.</span></div>`;
};

const renderError = (container, message) => {
  if (!container) return;
  container.innerHTML = `<div class="error-state"><strong>Unable to load data</strong><span>${escapeText(message)}</span></div>`;
};

const api = async (path, options = {}) => {
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (state.csrfToken && !headers.has("X-CSRF-Token")) {
    headers.set("X-CSRF-Token", state.csrfToken);
  }
  const response = await fetch(path, { credentials: "include", ...options, headers });
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const message = payload?.message || payload?.detail || `Request failed with ${response.status}`;
    throw new Error(message);
  }
  if (payload?.data?.csrf_token) {
    state.csrfToken = payload.data.csrf_token;
    localStorage.setItem("ayaka_csrf", state.csrfToken);
  }
  return payload;
};

const refreshCsrf = async () => {
  try {
    const payload = await api("/api/auth/csrf");
    state.csrfToken = payload?.data?.csrf_token || "";
    localStorage.setItem("ayaka_csrf", state.csrfToken);
  } catch {
    state.csrfToken = "";
  }
};

const loadStats = async () => {
  const targets = {
    total_requests: document.querySelector("[data-stat=total-requests]"),
    total_users: document.querySelector("[data-stat=total-users]"),
    total_api_keys: document.querySelector("[data-stat=total-api-keys]"),
    total_endpoints: document.querySelector("[data-stat=total-endpoints]"),
    total_downloads: document.querySelector("[data-stat=total-downloads]"),
    active_users: document.querySelector("[data-stat=active-users]"),
  };
  if (!Object.values(targets).some(Boolean)) return;
  try {
    const payload = await api("/api/statistics/public");
    const data = payload.data || {};
    Object.entries(targets).forEach(([key, element]) => {
      if (element) element.textContent = Number(data[key] || 0).toLocaleString();
    });
  } catch (error) {
    Object.values(targets).forEach((element) => {
      if (element) element.textContent = "—";
    });
    toast(error.message, "error");
  }
};

const setupChat = () => {
  const panel = document.querySelector("[data-chat-panel]");
  const toggle = document.querySelector("[data-chat-toggle]");
  const close = document.querySelector("[data-chat-close]");
  const form = document.querySelector("[data-chat-form]");
  const input = document.querySelector("[data-chat-input]");
  const log = document.querySelector("[data-chat-log]");
  if (!panel || !toggle || !form || !input || !log) return;
  toggle.addEventListener("click", () => {
    panel.hidden = !panel.hidden;
    panel.setAttribute("aria-hidden", String(panel.hidden));
    if (!panel.hidden && log.children.length === 0) {
      log.appendChild(messageNode("assistant", "Halo, saya membantu menjelaskan endpoint, membuat contoh CURL, JavaScript, Python, dan error API. Jika provider AI belum dikonfigurasi, saya tidak akan berpura-pura aktif."));
    }
  });
  if (close) close.addEventListener("click", () => { panel.hidden = true; panel.setAttribute("aria-hidden", "true"); });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    log.appendChild(messageNode("user", text));
    input.value = "";
    const pending = messageNode("assistant", "Loading...");
    log.appendChild(pending);
    try {
      const apiKey = document.querySelector("[data-api-key-input]")?.value.trim() || "";
      const response = await fetch("/api/ai/chat", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json", "X-API-Key": apiKey },
        body: JSON.stringify({ prompt: text }),
      });
      const payload = await response.json();
      pending.textContent = response.ok ? payload?.data?.reply || payload.message : payload.message || "AI provider is not configured";
    } catch (error) {
      pending.textContent = error.message;
    }
    log.scrollTop = log.scrollHeight;
    state.chatHistory.push(text);
  });
};

const messageNode = (role, text) => {
  const node = document.createElement("div");
  node.className = `chat-message chat-${role}`;
  node.textContent = text;
  return node;
};

const setupModals = () => {
  document.querySelectorAll("[data-confirm]").forEach((button) => {
    button.addEventListener("click", (event) => {
      if (!confirmAction(button.dataset.confirm)) event.preventDefault();
    });
  });
  document.querySelectorAll("[data-copy]").forEach((button) => {
    button.addEventListener("click", () => copyText(button.dataset.copy || button.textContent.trim()));
  });
  document.querySelectorAll("[data-copy-target]").forEach((button) => {
    button.addEventListener("click", () => {
      const target = document.querySelector(button.dataset.copyTarget);
      copyText(target?.textContent || target?.value || "");
    });
  });
};

const setupBottomNav = () => {
  const nav = document.querySelector(".bottom-nav");
  if (!nav) return;
  const links = [...nav.querySelectorAll("a")];
  const normalize = (value) => value.replace(/\/+$/, "") || "/";
  const updateActive = () => {
    const current = normalize(window.location.pathname);
    let best = null;
    links.forEach((link) => {
      const href = normalize(new URL(link.href, window.location.origin).pathname);
      const matches = href === "/" ? current === "/" : current === href || current.startsWith(`${href}/`);
      if (matches) best = link;
      link.classList.remove("is-active");
      link.setAttribute("aria-current", "false");
    });
    if (best) {
      best.classList.add("is-active");
      best.setAttribute("aria-current", "page");
    }
  };
  links.forEach((link) => {
    link.addEventListener("click", () => {
      links.forEach((node) => { node.classList.remove("is-active"); node.setAttribute("aria-current", "false"); });
      link.classList.add("is-active");
      link.setAttribute("aria-current", "page");
    });
  });
  updateActive();
  window.addEventListener("popstate", updateActive);
};

const setupScrollAnimation = () => {
  if (!("IntersectionObserver" in window)) return;
  const targets = document.querySelectorAll(".hero, .section, .card, .stat-card, .accordion");
  targets.forEach((target) => target.classList.add("scroll-reveal"));
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      entry.target.classList.toggle("is-visible", entry.isIntersecting);
      entry.target.classList.toggle("scroll-up", entry.boundingClientRect.top > 0);
    });
  }, { threshold: 0.12, rootMargin: "0px 0px -8% 0px" });
  targets.forEach((target) => observer.observe(target));
};

const setupSidebar = () => {
  const sidebar = document.querySelector("[data-sidebar]");
  const open = document.querySelector("[data-sidebar-open]");
  const close = document.querySelector("[data-sidebar-close]");
  if (!sidebar) return;
  if (open) open.addEventListener("click", () => { sidebar.classList.add("is-open"); sidebar.setAttribute("aria-hidden", "false"); });
  if (close) close.addEventListener("click", () => { sidebar.classList.remove("is-open"); sidebar.setAttribute("aria-hidden", "true"); });
  sidebar.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => { sidebar.classList.remove("is-open"); sidebar.setAttribute("aria-hidden", "true"); }));
};

document.addEventListener("DOMContentLoaded", () => {
  applyTheme(getTheme());
  const toggle = document.querySelector("[data-theme-toggle]");
  if (toggle) toggle.addEventListener("click", () => applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
  const enterprise = document.querySelector("[data-enterprise]");
  if (enterprise) enterprise.addEventListener("click", () => { window.location.href = "/plans"; });
  setupSidebar();
  setupModals();
  setupChat();
  setupBottomNav();
  setupScrollAnimation();
  loadStats();
  refreshCsrf();
  icons();
});

window.Ayaka = { api, toast, copyText, confirmAction, setBusy, renderJson, renderEmpty, renderError, jsonHighlight, refreshCsrf, state };
