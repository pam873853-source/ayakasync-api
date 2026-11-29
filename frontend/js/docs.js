const { api, toast, copyText, renderJson, renderEmpty, renderError, jsonHighlight, refreshCsrf } = window.Ayaka;
let endpoints = [];
let activeCategory = "";
let activeMethod = "";
let activeQuery = "";
const languages = ["curl", "node", "fetch", "python"];

const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
const baseUrl = () => window.location.origin;
const endpointUrl = (endpoint) => `${baseUrl()}${endpoint.path}`;
const apiKeyHeader = () => document.querySelector("[data-api-key-input]")?.value.trim() || "YOUR_API_KEY";

const methodBadge = (method) => {
  const normalized = String(method).toLowerCase();
  const cls = normalized === "get" ? "badge-get" : normalized === "post" ? "badge-post" : normalized === "upload" ? "badge-upload" : "";
  return `<span class="badge ${cls}">${escapeHtml(method)}</span>`;
};

const renderParams = (parameters = []) => {
  if (!parameters.length) return `<p class="muted">Tidak ada parameter.</p>`;
  return `<div class="table-wrap"><table class="param-table"><thead><tr><th>Name</th><th>In</th><th>Required</th><th>Type</th><th>Description</th></tr></thead><tbody>${parameters.map((param) => `<tr><td>${escapeHtml(param.name)}</td><td>${escapeHtml(param.in || "query")}</td><td>${param.required ? "Yes" : "No"}</td><td>${escapeHtml(param.type || "string")}</td><td>${escapeHtml(param.description || "")}</td></tr>`).join("")}</tbody></table></div>`;
};

const exampleBody = (endpoint) => endpoint.request_example || {};

const makeCurl = (endpoint) => {
  const body = JSON.stringify(exampleBody(endpoint));
  if (endpoint.method === "GET") {
    return `curl -X GET "${endpointUrl(endpoint)}" \\\n  -H "X-API-Key: ${apiKeyHeader()}"`;
  }
  return `curl -X ${endpoint.method} "${endpointUrl(endpoint)}" \\\n  -H "X-API-Key: ${apiKeyHeader()}" \\\n  -H "Content-Type: application/json" \\\n  -d '${body.replace(/'/g, "'\\''")}'`;
};

const makeNode = (endpoint) => `const response = await fetch("${endpointUrl(endpoint)}", {\n  method: "${endpoint.method}",\n  headers: { "X-API-Key": process.env.AYAKA_API_KEY, "Content-Type": "application/json" },\n  body: ${endpoint.method === "GET" ? "undefined" : JSON.stringify(exampleBody(endpoint), null, 2)}\n});\nconsole.log(await response.json());`;

const makeFetch = (endpoint) => `fetch("${endpointUrl(endpoint)}", {\n  method: "${endpoint.method}",\n  headers: { "X-API-Key": "YOUR_API_KEY", "Content-Type": "application/json" },\n  body: ${endpoint.method === "GET" ? "undefined" : JSON.stringify(exampleBody(endpoint), null, 2)}\n}).then((r) => r.json()).then(console.log);`;

const makePython = (endpoint) => `import requests\n\nresponse = requests.request(\n    "${endpoint.method}",\n    "${endpointUrl(endpoint)}",\n    headers={"X-API-Key": "YOUR_API_KEY", "Content-Type": "application/json"},\n    json=${endpoint.method === "GET" ? "None" : JSON.stringify(exampleBody(endpoint), null, 2).replace(/: true/g, ": True").replace(/: false/g, ": False").replace(/: null/g, ": None")},\n    timeout=60,\n)\nprint(response.json())`;

const codeFor = (endpoint, language) => {
  if (language === "node") return makeNode(endpoint);
  if (language === "fetch") return makeFetch(endpoint);
  if (language === "python") return makePython(endpoint);
  return makeCurl(endpoint);
};

const validUrl = (value) => {
  if (!value) return "";
  try { new URL(value); return value; } catch { return ""; }
};

const renderPlayground = (endpoint) => `<section class="playground card" data-playground="${escapeHtml(endpoint.slug)}" data-method="${escapeHtml(endpoint.method)}" data-path="${escapeHtml(endpoint.path)}" aria-label="API Playground">
  <h3>API Playground</h3>
  <form class="form" data-playground-form>
    <label>URL<input type="url" name="url" data-playground-url required placeholder="https://..." value="${escapeHtml(validUrl(exampleBody(endpoint).url))}"></label>
    <label>X-API-Key<input type="password" name="api_key" data-try-api-key autocomplete="off" placeholder="${endpoint.requires_api_key ? "X-API-Key" : "Optional X-API-Key"}" value="${escapeHtml(apiKeyHeader())}"></label>
    <label>Parameters JSON<textarea name="params" data-try-params>{}</textarea></label>
    <label>Body JSON<textarea name="body" data-try-body>${escapeHtml(JSON.stringify(exampleBody(endpoint), null, 2))}</textarea></label>
    <button class="btn btn-primary" type="submit" data-playground-submit>Kirim / Try It</button>
  </form>
  <div class="playground-loading" data-playground-loading hidden><div class="loading-spinner"></div><span>Loading...</span></div>
  <div class="playground-tabs" role="tablist" aria-label="Playground result">
    <button class="filter-chip is-active" type="button" role="tab" aria-selected="true" data-playground-tab="curl">cURL</button>
    <button class="filter-chip" type="button" role="tab" aria-selected="false" data-playground-tab="response">Response</button>
  </div>
  <section class="playground-panel is-active" role="tabpanel" data-playground-panel="curl">
    <pre class="code-block" data-playground-curl><code></code></pre>
    <button class="btn btn-small" type="button" data-copy-playground-curl>Copy</button>
  </section>
  <section class="playground-panel" role="tabpanel" data-playground-panel="response" hidden>
    <p class="endpoint-meta" data-playground-meta>Belum ada request.</p>
    <div data-playground-response><div class="empty-state">Jalankan Kirim / Try It untuk melihat status code, waktu respon, dan JSON asli.</div></div>
  </section>
</section>`;

const renderEndpoint = (endpoint) => {
  const id = `endpoint-${endpoint.slug}`;
  return `<details class="accordion endpoint-card" data-endpoint="${escapeHtml(endpoint.slug)}">
    <summary>${methodBadge(endpoint.method)}<span><strong>${escapeHtml(endpoint.name)}</strong><span class="endpoint-path">${escapeHtml(endpoint.path)}</span><span class="endpoint-meta"><span>${escapeHtml(endpoint.category)}</span><span>${endpoint.requires_api_key ? "X-API-Key" : "Public"}</span></span></span></summary>
    <div class="accordion-body">
      <p>${escapeHtml(endpoint.description)}</p>
      <p class="endpoint-path"><strong>${escapeHtml(endpoint.method)}</strong> ${escapeHtml(endpointUrl(endpoint))}</p>
      ${renderParams(endpoint.parameters)}
      <div class="grid grid-2"><div><h3>Contoh request</h3><div class="code-block"><code>${jsonHighlight(exampleBody(endpoint))}</code></div></div><div><h3>Contoh response</h3><div class="code-block"><code>${jsonHighlight(endpoint.response_example || {})}</code></div></div></div>
      <div class="code-actions"><button class="btn btn-small" type="button" data-copy-endpoint="${escapeHtml(endpoint.slug)}" data-copy-kind="url">Copy URL</button><button class="btn btn-small" type="button" data-copy-endpoint="${escapeHtml(endpoint.slug)}" data-copy-kind="curl">Copy CURL</button><button class="btn btn-small" type="button" data-copy-endpoint="${escapeHtml(endpoint.slug)}" data-copy-kind="javascript">Copy JavaScript</button><button class="btn btn-small" type="button" data-copy-endpoint="${escapeHtml(endpoint.slug)}" data-copy-kind="python">Copy Python</button></div>
      <div class="code-tabs" role="tablist">${languages.map((lang, index) => `<button class="btn btn-small code-tab ${index === 0 ? "is-active" : ""}" type="button" data-code-tab="${lang}">${lang === "node" ? "Node.js" : lang === "fetch" ? "JavaScript Fetch" : lang.toUpperCase()}</button>`).join("")}</div>
      <pre class="code-block" data-code-output="${escapeHtml(endpoint.slug)}"><code>${escapeHtml(codeFor(endpoint, "curl"))}</code></pre>
      ${renderPlayground(endpoint)}
      <p class="muted">Provider status dan konfigurasi ditampilkan dari backend. Tidak ada hasil palsu.</p>
    </div>
  </details>`;
};

const render = () => {
  const list = document.querySelector("[data-endpoint-list]");
  const count = document.querySelector("[data-endpoint-count]");
  const filtered = endpoints.filter((endpoint) => {
    const haystack = `${endpoint.name} ${endpoint.description} ${endpoint.path} ${endpoint.category}`.toLowerCase();
    return (!activeQuery || haystack.includes(activeQuery.toLowerCase())) && (!activeCategory || endpoint.category === activeCategory) && (!activeMethod || endpoint.method === activeMethod);
  });
  if (count) count.textContent = `${filtered.length} / ${endpoints.length} ENDPOINT`;
  if (!list) return;
  if (!filtered.length) renderEmpty(list, "Tidak ada endpoint yang cocok");
  else {
    list.innerHTML = filtered.map(renderEndpoint).join("");
    if (window.lucide) window.lucide.createIcons();
  }
};

const renderCategories = () => {
  const container = document.querySelector("[data-category-filters]");
  if (!container) return;
  const categories = [...new Set(endpoints.map((endpoint) => endpoint.category))].sort();
  container.innerHTML = [`<button class="filter-chip ${activeCategory === "" ? "is-active" : ""}" type="button" data-category="">Semua</button>`, ...categories.map((category) => `<button class="filter-chip ${activeCategory === category ? "is-active" : ""}" type="button" data-category="${escapeHtml(category)}">${escapeHtml(category)}</button>`)].join("");
};

const load = async () => {
  const list = document.querySelector("[data-endpoint-list]");
  try {
    const payload = await api("/api/docs/endpoints");
    endpoints = payload.data || [];
    const params = new URLSearchParams(window.location.search);
    activeCategory = params.get("category") || "";
    activeMethod = params.get("method") || "";
    activeQuery = params.get("q") || "";
    const search = document.querySelector("[data-endpoint-search]");
    if (search) search.value = activeQuery;
    renderCategories();
    render();
  } catch (error) {
    renderError(list, error.message);
    toast(error.message, "error");
  }
};

const findEndpoint = (slug) => endpoints.find((endpoint) => endpoint.slug === slug);

const readJson = (value, fallback) => {
  if (!value || !value.trim()) return fallback;
  return JSON.parse(value);
};

const shellQuote = (value) => `'${String(value ?? "").replace(/'/g, `'\\''`)}'`;

const buildPlaygroundRequest = (form, playground) => {
  const params = readJson(form.querySelector("[data-try-params]")?.value || "{}", {});
  const body = readJson(form.querySelector("[data-try-body]")?.value || "{}", {});
  const enteredUrl = form.querySelector("[data-playground-url]")?.value.trim() || "";
  const apiKey = form.querySelector("[data-try-api-key]")?.value.trim() || "";
  const method = playground.dataset.method || "GET";
  const path = playground.dataset.path || "";
  const url = new URL(path, window.location.origin);
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null) url.searchParams.set(key, String(value));
  });
  const hasUrlParam = Object.prototype.hasOwnProperty.call(params || {}, "url") || String(path).includes("url");
  if (enteredUrl && hasUrlParam) {
    url.searchParams.set("url", enteredUrl);
    if (method !== "GET" && body && typeof body === "object") body.url = enteredUrl;
  }
  const headers = { "Content-Type": "application/json" };
  if (apiKey) headers["X-API-Key"] = apiKey;
  const options = { method, headers, credentials: "include" };
  if (method !== "GET" && method !== "HEAD") options.body = JSON.stringify(body || {});
  return { url: url.toString(), options };
};

const renderCurl = (form, playground) => {
  let request;
  try { request = buildPlaygroundRequest(form, playground); } catch { return; }
  const parts = [`curl -X ${request.options.method} ${shellQuote(request.url)}`];
  const headers = request.options.headers || {};
  Object.entries(headers).forEach(([key, value]) => parts.push(`-H ${shellQuote(`${key}: ${value}`)}`));
  if (request.options.body) parts.push(`--data-raw ${shellQuote(request.options.body)}`);
  const output = playground.querySelector("[data-playground-curl]");
  if (output) output.textContent = parts.join(" \\\n  ");
};

const updateCurl = (form, playground) => renderCurl(form, playground);

document.addEventListener("click", (event) => {
  const category = event.target.closest("[data-category]");
  if (category) { activeCategory = category.dataset.category; renderCategories(); render(); }
  const method = event.target.closest("[data-method-filter]");
  if (method) { activeMethod = method.value; render(); }
  const copy = event.target.closest("[data-copy-endpoint]");
  if (copy) {
    const endpoint = findEndpoint(copy.dataset.copyEndpoint);
    if (endpoint) {
      const kind = copy.dataset.copyKind;
      const text = kind === "url" ? endpointUrl(endpoint) : kind === "curl" ? codeFor(endpoint, "curl") : kind === "javascript" ? codeFor(endpoint, "fetch") : codeFor(endpoint, "python");
      copyText(text);
    }
  }
  const tab = event.target.closest("[data-code-tab]");
  if (tab) {
    const card = tab.closest(".endpoint-card");
    const slug = card.dataset.endpoint;
    const endpoint = findEndpoint(slug);
    const output = card.querySelector("[data-code-output]");
    card.querySelectorAll(".code-tab").forEach((node) => node.classList.remove("is-active"));
    tab.classList.add("is-active");
    output.querySelector("code").textContent = codeFor(endpoint, tab.dataset.codeTab);
  }
  const searchButton = event.target.closest("[data-endpoint-search-button]");
  if (searchButton) { activeQuery = document.querySelector("[data-endpoint-search]")?.value || ""; render(); }
  const copyCurl = event.target.closest("[data-copy-playground-curl]");
  if (copyCurl) {
    const panel = copyCurl.closest(".playground");
    copyText(panel.querySelector("[data-playground-curl]")?.textContent || "");
  }
  const playgroundTab = event.target.closest("[data-playground-tab]");
  if (playgroundTab) {
    const panelRoot = playgroundTab.closest(".playground");
    const selected = playgroundTab.dataset.playgroundTab;
    panelRoot.querySelectorAll("[data-playground-tab]").forEach((node) => {
      const active = node.dataset.playgroundTab === selected;
      node.classList.toggle("is-active", active);
      node.setAttribute("aria-selected", String(active));
    });
    panelRoot.querySelectorAll("[data-playground-panel]").forEach((node) => {
      const active = node.dataset.playgroundPanel === selected;
      node.classList.toggle("is-active", active);
      node.hidden = !active;
    });
  }
});

document.addEventListener("change", (event) => {
  if (event.target.matches("[data-method-filter]")) { activeMethod = event.target.value; render(); }
});

document.addEventListener("submit", async (event) => {
  const form = event.target.closest("[data-playground-form]");
  if (!form) return;
  event.preventDefault();
  const playground = form.closest("[data-playground]");
  const slug = playground.dataset.playground;
  const responsePanel = playground.querySelector("[data-playground-panel=response]");
  const result = playground.querySelector("[data-playground-response]");
  const meta = playground.querySelector("[data-playground-meta]");
  const loading = playground.querySelector("[data-playground-loading]");
  const button = form.querySelector("[data-playground-submit]");
  if (!form.reportValidity()) return;
  renderCurl(form, playground);
  playground.querySelectorAll("[data-playground-tab]").forEach((node) => {
    const active = node.dataset.playgroundTab === "response";
    node.classList.toggle("is-active", active);
    node.setAttribute("aria-selected", String(active));
  });
  playground.querySelectorAll("[data-playground-panel]").forEach((node) => {
    const active = node.dataset.playgroundPanel === "response";
    node.classList.toggle("is-active", active);
    node.hidden = !active;
  });
  loading.hidden = false;
  button.disabled = true;
  const started = performance.now();
  try {
    const request = buildPlaygroundRequest(form, playground);
    updateCurl(form, playground);
    const response = await fetch(request.url, request.options);
    const elapsed = Math.round(performance.now() - started);
    const raw = await response.text();
    let parsed = raw;
    try { parsed = raw ? JSON.parse(raw) : null; } catch { parsed = raw; }
    meta.innerHTML = `<span class="badge ${response.ok ? "badge-get" : "badge-error"}">HTTP ${response.status}</span> <span>${elapsed} ms</span> <span>${escapeHtml(response.statusText || "")}</span>`;
    renderJson(result, parsed);
    if (!response.ok) {
      const message = parsed?.message || parsed?.detail || raw || `HTTP ${response.status}`;
      result.insertAdjacentHTML("afterbegin", `<div class="error-state"><strong>Error ${response.status}</strong><span>${escapeHtml(message)}</span></div>`);
    }
  } catch (error) {
    const elapsed = Math.round(performance.now() - started);
    meta.innerHTML = `<span class="badge badge-error">Network Error</span> <span>${elapsed} ms</span>`;
    renderJson(result, { error: error.message || String(error) });
    result.insertAdjacentHTML("afterbegin", `<div class="error-state"><strong>Request failed</strong><span>${escapeHtml(error.message || String(error))}</span></div>`);
  } finally {
    loading.hidden = true;
    button.disabled = false;
  }
});

document.addEventListener("input", (event) => {
  if (event.target.matches("[data-endpoint-search]")) { activeQuery = event.target.value; render(); }
  const form = event.target.closest("[data-playground-form]");
  if (form) renderCurl(form, form.closest("[data-playground]"));
});

document.addEventListener("DOMContentLoaded", () => { load(); refreshCsrf(); });
