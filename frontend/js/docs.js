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
      <details class="accordion"><summary>Try It</summary><div class="accordion-body"><form data-try-it="${escapeHtml(endpoint.slug)}" class="form">
        <input type="password" data-try-api-key autocomplete="off" placeholder="X-API-Key" value="${escapeHtml(apiKeyHeader())}">
        <label>Parameters JSON<textarea data-try-params>{}</textarea></label><label>Body JSON<textarea data-try-body>${escapeHtml(JSON.stringify(exampleBody(endpoint), null, 2))}</textarea></label>
        <button class="btn btn-primary" type="submit">Submit</button><div data-try-result="${escapeHtml(endpoint.slug)}"></div>
      </form></div></details>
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
});

document.addEventListener("change", (event) => {
  if (event.target.matches("[data-method-filter]")) { activeMethod = event.target.value; render(); }
});

document.addEventListener("submit", async (event) => {
  const form = event.target.closest("[data-try-it]");
  if (!form) return;
  event.preventDefault();
  const slug = form.dataset.tryIt;
  const endpoint = findEndpoint(slug);
  const result = document.querySelector(`[data-try-result="${slug}"]`);
  const button = form.querySelector("button[type=submit]");
  let params = {};
  let body = {};
  try {
    params = JSON.parse(form.querySelector("[data-try-params]").value || "{}");
    body = JSON.parse(form.querySelector("[data-try-body]").value || "{}");
  } catch {
    result.innerHTML = `<div class="error-state">JSON parameter tidak valid.</div>`;
    return;
  }
  button.disabled = true;
  button.textContent = "Loading...";
  try {
    const apiKey = form.querySelector("[data-try-api-key]").value.trim();
    const payload = await api(`/api/docs/try-it?slug=${encodeURIComponent(slug)}`, { method: "POST", headers: apiKey ? { "X-API-Key": apiKey } : {}, body: JSON.stringify({ params, body, api_key: apiKey || null }) });
    const data = payload.data || {};
    result.innerHTML = `<div class="card"><p><strong>HTTP ${data.status_code}</strong> · ${data.response_time}</p></div>`;
    renderJson(result.querySelector(".card"), data.response);
    result.querySelector(".card").insertAdjacentHTML("afterbegin", `<p><strong>HTTP ${data.status_code}</strong> · ${data.response_time}</p>`);
  } catch (error) {
    result.innerHTML = `<div class="error-state">${escapeHtml(error.message)}</div>`;
  } finally {
    button.disabled = false;
    button.textContent = "Submit";
  }
});

document.addEventListener("input", (event) => {
  if (event.target.matches("[data-endpoint-search]")) { activeQuery = event.target.value; render(); }
});

document.addEventListener("DOMContentLoaded", () => { load(); refreshCsrf(); });
