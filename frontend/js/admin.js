const { api, toast, confirmAction, renderEmpty, renderError, renderJson, refreshCsrf } = window.Ayaka;
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

const setContainer = (selector, html) => { const node = document.querySelector(selector); if (node) node.innerHTML = html; };
const empty = (selector, message) => { const node = document.querySelector(selector); if (node) renderEmpty(node, message); };

const loadDashboard = async () => {
  try {
    const payload = await api("/api/admin/dashboard");
    const data = payload.data || {};
    const labels = { total_users: "Total Users", total_requests: "Total API Requests", total_api_keys: "Total API Keys", total_payments: "Total Payments", pending_payments: "Pending Payments", total_revenue: "Total Revenue", active_subscriptions: "Active Subscriptions", total_redeem_codes: "Total Redeem Codes", total_endpoints: "Endpoint aktif" };
    setContainer("[data-admin-stats]", Object.entries(labels).map(([key, label]) => `<article class="stat-card"><span>${label}</span><strong>${escapeHtml(data[key] ?? 0)}</strong></article>`).join(""));
  } catch (error) { renderError(document.querySelector("[data-admin-stats]"), error.message); }
};

const loadUsers = async () => {
  const q = document.querySelector("[data-user-search]")?.value || "";
  try {
    const payload = await api(`/api/admin/users?q=${encodeURIComponent(q)}`);
    const users = payload.data || [];
    if (!users.length) return empty("[data-admin-users]", "Tidak ada pengguna");
    setContainer("[data-admin-users]", `<div class="table-wrap"><table><thead><tr><th>User</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>${users.map((user) => `<tr><td>${escapeHtml(user.username)}<br><span class="muted">${escapeHtml(user.email)}</span></td><td>${escapeHtml(user.role)}</td><td>${user.is_active ? "active" : "inactive"}${user.is_suspended ? " suspended" : ""}</td><td><button class="btn btn-small" data-suspend-user="${user.id}">Suspend</button><button class="btn btn-small" data-role-user="${user.id}">Role</button><button class="btn btn-small btn-danger" data-delete-user="${user.id}">Delete</button></td></tr>`).join("")}</tbody></table></div>`);
  } catch (error) { renderError(document.querySelector("[data-admin-users]"), error.message); }
};

const loadEndpoints = async () => {
  try {
    const payload = await api("/api/admin/endpoints");
    const endpoints = payload.data || [];
    if (!endpoints.length) return empty("[data-admin-endpoints]", "Tidak ada endpoint");
    setContainer("[data-admin-endpoints]", `<div class="table-wrap"><table><thead><tr><th>Endpoint</th><th>Category</th><th>Method</th><th>Status</th><th>Action</th></tr></thead><tbody>${endpoints.map((endpoint) => `<tr><td>${escapeHtml(endpoint.name)}<br><code>${escapeHtml(endpoint.path)}</code></td><td>${escapeHtml(endpoint.category)}</td><td>${escapeHtml(endpoint.method)}</td><td>${endpoint.is_active ? "active" : "inactive"}</td><td><button class="btn btn-small" data-endpoint-toggle="${endpoint.id}" data-active="${endpoint.is_active}">Toggle</button><button class="btn btn-small" data-endpoint-edit="${endpoint.id}">Edit</button><button class="btn btn-small btn-danger" data-endpoint-delete="${endpoint.id}">Delete</button></td></tr>`).join("")}</tbody></table></div>`);
  } catch (error) { renderError(document.querySelector("[data-admin-endpoints]"), error.message); }
};

const loadPlans = async () => {
  try {
    const payload = await api("/api/admin/plans");
    const plans = payload.data || [];
    setContainer("[data-admin-plans]", plans.map((plan) => `<article class="card"><h2>${escapeHtml(plan.name)}</h2><p>${plan.price} ${plan.currency}</p><p>Batas request: ${plan.request_limit ?? "atur"} · API Keys: ${plan.max_api_keys ?? "atur"} · Durasi: ${plan.duration_days ?? "atur"}</p><button class="btn btn-small" data-plan-edit="${plan.id}">Edit paket</button><button class="btn btn-small" data-plan-toggle="${plan.id}" data-active="${plan.is_active}">Toggle</button></article>`).join(""));
  } catch (error) { renderError(document.querySelector("[data-admin-plans]"), error.message); }
};

const loadPayments = async () => {
  try {
    const payload = await api("/api/admin/payments");
    const payments = payload.data || [];
    if (!payments.length) return empty("[data-admin-payments]", "Tidak ada pembayaran");
    setContainer("[data-admin-payments]", `<div class="table-wrap"><table><thead><tr><th>Order</th><th>User</th><th>Amount</th><th>Status</th><th>Proof</th><th>Action</th></tr></thead><tbody>${payments.map((payment) => `<tr><td>${escapeHtml(payment.order_number)}</td><td>${payment.user_id}</td><td>${payment.amount}</td><td>${escapeHtml(payment.status)}</td><td><button class="btn btn-small" data-proof-payment="${payment.id}">Lihat bukti</button></td><td><button class="btn btn-small" data-approve-payment="${payment.id}">Approve</button><button class="btn btn-small btn-danger" data-reject-payment="${payment.id}">Reject</button></td></tr>`).join("")}</tbody></table></div>`);
  } catch (error) { renderError(document.querySelector("[data-admin-payments]"), error.message); }
};

const loadRedeem = async () => {
  try {
    const payload = await api("/api/admin/redeem");
    const codes = payload.data || [];
    setContainer("[data-admin-redeem]", codes.map((code) => `<article class="card"><strong>${escapeHtml(code.code)}</strong><p>${escapeHtml(code.discount_type)} · ${code.discount_value}</p><p>${code.used_count}${code.max_uses ? ` / ${code.max_uses}` : ""} used · ${code.is_active ? "active" : "inactive"}</p><button class="btn btn-small" data-redeem-toggle="${code.id}" data-active="${code.is_active}">Toggle</button><button class="btn btn-small btn-danger" data-redeem-delete="${code.id}">Delete</button></article>`).join(""));
  } catch (error) { renderError(document.querySelector("[data-admin-redeem]"), error.message); }
};

const loadProviders = async () => {
  try {
    const payload = await api("/api/admin/providers");
    renderJson(document.querySelector("[data-admin-providers]"), payload.data || {});
  } catch (error) { renderError(document.querySelector("[data-admin-providers]"), error.message); }
};

const loadSettings = async () => {
  try {
    const payload = await api("/api/admin/settings");
    const settings = payload.data || [];
    setContainer("[data-admin-settings]", settings.map((setting) => `<article class="card"><strong>${escapeHtml(setting.key)}</strong><pre class="code-block">${escapeHtml(JSON.stringify(setting.value, null, 2))}</pre><button class="btn btn-small" data-setting-edit="${escapeHtml(setting.key)}">Edit</button></article>`).join(""));
  } catch (error) { renderError(document.querySelector("[data-admin-settings]"), error.message); }
};

const loadLogs = async () => {
  try {
    const payload = await api("/api/admin/logs");
    const logs = payload.data || [];
    if (!logs.length) return empty("[data-admin-logs]", "Tidak ada admin logs");
    setContainer("[data-admin-logs]", logs.map((log) => `<article class="card"><strong>${escapeHtml(log.action)}</strong><p class="muted">${escapeHtml(log.entity_type)} · ${escapeHtml(log.entity_id || "")} · ${log.created_at}</p><pre class="code-block">${escapeHtml(JSON.stringify(log.metadata, null, 2))}</pre></article>`).join(""));
  } catch (error) { renderError(document.querySelector("[data-admin-logs]"), error.message); }
};

const showTab = (name) => {
  document.querySelectorAll("[data-admin-tab]").forEach((button) => button.classList.toggle("is-active", button.dataset.adminTab === name));
  document.querySelectorAll("[data-admin-panel]").forEach((panel) => panel.classList.toggle("is-active", panel.dataset.adminPanel === name));
};

document.addEventListener("click", async (event) => {
  const tab = event.target.closest("[data-admin-tab]");
  if (tab) showTab(tab.dataset.adminTab);
  const loadUsersButton = event.target.closest("[data-load-users]"); if (loadUsersButton) await loadUsers();
  const suspend = event.target.closest("[data-suspend-user]"); if (suspend && confirmAction("Suspend this user?")) { try { await api(`/api/admin/users/${suspend.dataset.suspendUser}/suspend`, { method: "POST", body: "{}" }); await loadUsers(); } catch (error) { toast(error.message, "error"); } }
  const role = event.target.closest("[data-role-user]"); if (role) { const newRole = window.prompt("Role: user, admin, owner", "user"); if (newRole) { try { await api(`/api/admin/users/${role.dataset.roleUser}`, { method: "PATCH", body: JSON.stringify({ role: newRole }) }); await loadUsers(); } catch (error) { toast(error.message, "error"); } } }
  const deleteUser = event.target.closest("[data-delete-user]"); if (deleteUser && confirmAction("Delete this user?")) { try { await api(`/api/admin/users/${deleteUser.dataset.deleteUser}?confirm=true`, { method: "DELETE" }); await loadUsers(); } catch (error) { toast(error.message, "error"); } }
  const endpointToggle = event.target.closest("[data-endpoint-toggle]"); if (endpointToggle) { try { await api(`/api/admin/endpoints/${endpointToggle.dataset.endpointToggle}/${endpointToggle.dataset.active === "true" ? "deactivate" : "activate"}`, { method: "POST", body: "{}" }); await loadEndpoints(); } catch (error) { toast(error.message, "error"); } }
  const endpointDelete = event.target.closest("[data-endpoint-delete]"); if (endpointDelete && confirmAction("Delete endpoint?")) { try { await api(`/api/admin/endpoints/${endpointDelete.dataset.endpointDelete}`, { method: "DELETE" }); await loadEndpoints(); } catch (error) { toast(error.message, "error"); } }
  const endpointEdit = event.target.closest("[data-endpoint-edit]"); if (endpointEdit) { const name = window.prompt("Endpoint name", ""); if (name) { try { await api(`/api/admin/endpoints/${endpointEdit.dataset.endpointEdit}`, { method: "PATCH", body: JSON.stringify({ name }) }); await loadEndpoints(); } catch (error) { toast(error.message, "error"); } } }
  const planEdit = event.target.closest("[data-plan-edit]"); if (planEdit) { const price = window.prompt("Price", ""); if (price !== null) { try { await api(`/api/admin/plans/${planEdit.dataset.planEdit}`, { method: "PATCH", body: JSON.stringify({ price }) }); await loadPlans(); } catch (error) { toast(error.message, "error"); } } }
  const planToggle = event.target.closest("[data-plan-toggle]"); if (planToggle) { try { await api(`/api/admin/plans/${planToggle.dataset.planToggle}`, { method: "PATCH", body: JSON.stringify({ is_active: planToggle.dataset.active !== "true" }) }); await loadPlans(); } catch (error) { toast(error.message, "error"); } }
  const proof = event.target.closest("[data-proof-payment]"); if (proof) { try { const payload = await api(`/api/admin/payments/${proof.dataset.proofPayment}/proofs`); renderJson(document.querySelector("[data-admin-result]"), payload); } catch (error) { toast(error.message, "error"); } }
  const approve = event.target.closest("[data-approve-payment]"); if (approve && confirmAction("Approve payment?")) { try { await api(`/api/admin/payments/${approve.dataset.approvePayment}/approve`, { method: "POST", body: "{}" }); await loadPayments(); } catch (error) { toast(error.message, "error"); } }
  const reject = event.target.closest("[data-reject-payment]"); if (reject) { const reason = window.prompt("Alasan penolakan", "Invalid proof"); if (reason) { try { await api(`/api/admin/payments/${reject.dataset.rejectPayment}/reject`, { method: "POST", body: JSON.stringify({ reason }) }); await loadPayments(); } catch (error) { toast(error.message, "error"); } } }
  const redeemToggle = event.target.closest("[data-redeem-toggle]"); if (redeemToggle) { try { await api(`/api/admin/redeem/${redeemToggle.dataset.redeemToggle}`, { method: "PATCH", body: JSON.stringify({ is_active: redeemToggle.dataset.active !== "true" }) }); await loadRedeem(); } catch (error) { toast(error.message, "error"); } }
  const redeemDelete = event.target.closest("[data-redeem-delete]"); if (redeemDelete && confirmAction("Delete redeem code?")) { try { await api(`/api/admin/redeem/${redeemDelete.dataset.redeemDelete}`, { method: "DELETE" }); await loadRedeem(); } catch (error) { toast(error.message, "error"); } }
  const settingEdit = event.target.closest("[data-setting-edit]"); if (settingEdit) { const value = window.prompt("JSON value", "null"); if (value !== null) { try { await api(`/api/admin/settings/${encodeURIComponent(settingEdit.dataset.settingEdit)}`, { method: "PATCH", body: JSON.stringify({ key: settingEdit.dataset.settingEdit, value: JSON.parse(value) }) }); await loadSettings(); } catch (error) { toast(error.message, "error"); } } }
});

document.addEventListener("submit", async (event) => {
  const endpointForm = event.target.closest("[data-endpoint-form]"); if (endpointForm) { event.preventDefault(); const data = Object.fromEntries(new FormData(endpointForm)); try { await api("/api/admin/endpoints", { method: "POST", body: JSON.stringify(data) }); endpointForm.reset(); await loadEndpoints(); } catch (error) { toast(error.message, "error"); } }
  const redeemForm = event.target.closest("[data-redeem-admin-form]"); if (redeemForm) { event.preventDefault(); const data = Object.fromEntries(new FormData(redeemForm)); const body = { code: data.code || null, discount_type: data.discount_type, discount_value: data.discount_value, max_uses: data.max_uses === "" ? null : Number(data.max_uses), per_user_limit: Number(data.per_user_limit || 1), applicable_plans: data.applicable_plans ? data.applicable_plans.split(",").map((value) => value.trim()).filter(Boolean) : [] }; try { await api("/api/admin/redeem", { method: "POST", body: JSON.stringify(body) }); redeemForm.reset(); await loadRedeem(); } catch (error) { toast(error.message, "error"); } }
});

document.addEventListener("DOMContentLoaded", async () => { await refreshCsrf(); await loadDashboard(); await loadUsers(); await loadEndpoints(); await loadPlans(); await loadPayments(); await loadRedeem(); await loadSettings(); await loadProviders(); await loadLogs(); });
