const { api, toast, copyText, confirmAction, renderEmpty, renderError, refreshCsrf } = window.Ayaka;
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
const apiKeySession = { apiKey: "" };

const loadProfile = async () => {
  try {
    const payload = await api("/api/auth/me");
    const user = payload.data?.user || {};
    document.querySelectorAll("[data-user-name]").forEach((node) => { node.textContent = user.display_name || user.username || "Profil"; });
    const meta = document.querySelector("[data-profile-meta]");
    if (meta) meta.textContent = `${user.email || ""} · ${user.username || ""} · ID ${user.id || "—"}`;
    const role = document.querySelector("[data-profile-role]"); if (role) role.textContent = user.role || "—";
    const requests = document.querySelector("[data-profile-total-requests]"); if (requests) requests.textContent = "—";
    const keys = document.querySelector("[data-profile-total-keys]"); if (keys) keys.textContent = "—";
  } catch (error) { toast(error.message, "error"); }
};

const keyRow = (key) => `<tr><td>${escapeHtml(key.name)}</td><td><code>${escapeHtml(key.key_prefix)}…${escapeHtml(key.last4)}</code></td><td>${key.is_active && !key.revoked_at ? "Active" : "Revoked"}</td><td>${key.request_count}</td><td>${key.last_used_at || "—"}</td><td><div class="code-actions"><button class="btn btn-small" type="button" data-rename-key="${key.id}">Rename</button><button class="btn btn-small" type="button" data-regenerate-key="${key.id}">Regenerate</button><button class="btn btn-small" type="button" data-revoke-key="${key.id}">Revoke</button><button class="btn btn-small btn-danger" type="button" data-delete-key="${key.id}">Delete</button></div></td></tr>`;

const loadKeys = async () => {
  const container = document.querySelector("[data-api-keys]");
  if (!container) return;
  try {
    const payload = await api("/api/api-keys");
    const keys = payload.data || [];
    const count = document.querySelector("[data-profile-total-keys]"); if (count) count.textContent = String(keys.filter((key) => key.is_active && !key.revoked_at).length);
    if (!keys.length) { renderEmpty(container, "Belum ada API Key"); return; }
    container.innerHTML = `<table><thead><tr><th>Name</th><th>Key</th><th>Status</th><th>Requests</th><th>Last used</th><th>Action</th></tr></thead><tbody>${keys.map(keyRow).join("")}</tbody></table>`;
  } catch (error) { renderError(container, error.message); }
};

const showNewKey = (key) => {
  const container = document.querySelector("[data-new-key]");
  if (!container || !key) return;
  apiKeySession.apiKey = key;
  container.innerHTML = `<div class="card"><p>Salin sekarang. Secret hanya ditampilkan sekali.</p><pre class="code-block" data-secret-key>${escapeHtml(key)}</pre><button class="btn btn-primary btn-small" type="button" data-copy-secret>Copy API Key</button></div>`;
};

const loadPayments = async () => {
  const container = document.querySelector("[data-payments]");
  if (!container) return;
  try {
    const payload = await api("/api/payments/mine");
    const payments = payload.data || [];
    if (!payments.length) { renderEmpty(container, "Belum ada riwayat pembayaran"); return; }
    container.innerHTML = `<div class="table-wrap"><table><thead><tr><th>Order</th><th>Status</th><th>Amount</th><th>Created</th></tr></thead><tbody>${payments.map((payment) => `<tr><td>${escapeHtml(payment.order_number)}</td><td>${escapeHtml(payment.status)}</td><td>${payment.amount}</td><td>${payment.created_at}</td></tr>`).join("")}</tbody></table></div>`;
  } catch (error) { renderError(container, error.message); }
};

const loadUsage = async () => {
  const key = apiKeySession.apiKey;
  const usage = document.querySelector("[data-usage]");
  if (!usage || !key) { if (usage) usage.textContent = "Buat API Key untuk melihat penggunaan."; return; }
  try {
    const payload = await api("/api/account/usage", { headers: { "X-API-Key": key } });
    usage.textContent = JSON.stringify(payload.data, null, 2);
  } catch (error) { usage.textContent = error.message; }
};

document.addEventListener("submit", async (event) => {
  const form = event.target.closest("[data-api-key-form]");
  if (!form) return;
  event.preventDefault();
  await refreshCsrf();
  const name = form.querySelector("input[name=name]").value.trim();
  try {
    const payload = await api("/api/api-keys", { method: "POST", body: JSON.stringify({ name }) });
    showNewKey(payload.data?.key || "");
    form.reset();
    await loadKeys();
    toast("API Key created");
  } catch (error) { toast(error.message, "error"); }
});

document.addEventListener("click", async (event) => {
  const copySecret = event.target.closest("[data-copy-secret]");
  if (copySecret) { await copyText(document.querySelector("[data-secret-key]")?.textContent || ""); }
  const rename = event.target.closest("[data-rename-key]");
  if (rename) {
    const name = window.prompt("New API key name", "");
    if (!name) return;
    try { await api(`/api/api-keys/${rename.dataset.renameKey}/rename`, { method: "PATCH", body: JSON.stringify({ name }) }); await loadKeys(); } catch (error) { toast(error.message, "error"); }
  }
  const revoke = event.target.closest("[data-revoke-key]");
  if (revoke && confirmAction("Revoke this API Key?")) {
    try { await api(`/api/api-keys/${revoke.dataset.revokeKey}/revoke`, { method: "POST", body: "{}" }); await loadKeys(); } catch (error) { toast(error.message, "error"); }
  }
  const regenerate = event.target.closest("[data-regenerate-key]");
  if (regenerate && confirmAction("Regenerate this API Key? Old key will stop working.")) {
    try { const payload = await api(`/api/api-keys/${regenerate.dataset.regenerateKey}/regenerate`, { method: "POST", body: "{}" }); showNewKey(payload.data?.key || ""); await loadKeys(); } catch (error) { toast(error.message, "error"); }
  }
  const remove = event.target.closest("[data-delete-key]");
  if (remove && confirmAction("Delete this API Key?")) {
    try { await api(`/api/api-keys/${remove.dataset.deleteKey}`, { method: "DELETE" }); await loadKeys(); } catch (error) { toast(error.message, "error"); }
  }
});

document.addEventListener("DOMContentLoaded", () => { loadProfile(); loadKeys(); loadPayments(); loadUsage(); refreshCsrf(); });
