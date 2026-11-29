const { api, toast, refreshCsrf } = window.Ayaka;

const showError = (target, message) => { if (target) target.innerHTML = `<div class="error-state">${message}</div>`; };
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

const applyRole = (user) => {
  document.querySelectorAll("[data-admin-only]").forEach((node) => { node.hidden = !user || !["admin", "owner"].includes(user.role); });
  document.querySelectorAll("[data-owner-only]").forEach((node) => { node.hidden = !user || user.role !== "owner"; });
};

const loadMe = async () => {
  try {
    const payload = await api("/api/auth/me");
    applyRole(payload.data?.user);
    document.querySelectorAll("[data-user-name]").forEach((node) => { node.textContent = payload.data?.user?.display_name || payload.data?.user?.username || ""; });
    if (payload.data?.user?.must_change_password && window.location.pathname === "/profile") {
      window.location.hash = "settings";
    }
  } catch {
    applyRole(null);
  }
};

document.addEventListener("submit", async (event) => {
  const form = event.target;
  const result = form.querySelector("[data-form-result]");
  if (form.matches("[data-login-form]")) {
    event.preventDefault();
    const data = new FormData(form);
    try { await refreshCsrf(); await api("/api/auth/login", { method: "POST", body: JSON.stringify(Object.fromEntries(data)) }); window.location.href = "/profile"; }
    catch (error) { showError(result, escapeHtml(error.message)); toast(error.message, "error"); }
  }
  if (form.matches("[data-register-form]")) {
    event.preventDefault();
    const data = new FormData(form);
    try { await api("/api/auth/register", { method: "POST", body: JSON.stringify(Object.fromEntries(data)) }); window.location.href = "/profile"; }
    catch (error) { showError(result, escapeHtml(error.message)); toast(error.message, "error"); }
  }
  if (form.matches("[data-forgot-form]")) {
    event.preventDefault();
    const data = new FormData(form);
    try { await api("/api/auth/forgot-password", { method: "POST", body: JSON.stringify(Object.fromEntries(data)) }); showError(result, "Jika email terdaftar, reset link dikirim."); }
    catch (error) { showError(result, escapeHtml(error.message)); }
  }
  if (form.matches("[data-reset-form]")) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form));
    const token = new URLSearchParams(window.location.search).get("token") || data.token || "";
    try { await api("/api/auth/reset-password", { method: "POST", body: JSON.stringify({ token, new_password: data.new_password }) }); window.location.href = "/login"; }
    catch (error) { showError(result, escapeHtml(error.message)); }
  }
  if (form.matches("[data-change-password-form]")) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form));
    try { await api("/api/auth/change-password", { method: "POST", body: JSON.stringify(data) }); toast("Password changed"); }
    catch (error) { showError(result, escapeHtml(error.message)); toast(error.message, "error"); }
  }
});

document.addEventListener("click", async (event) => {
  if (event.target.closest("[data-logout]")) {
    event.preventDefault();
    try { await api("/api/auth/logout", { method: "POST", body: "{}" }); } catch {}
    window.location.href = "/login";
  }
});

document.addEventListener("DOMContentLoaded", () => { loadMe(); refreshCsrf(); });
