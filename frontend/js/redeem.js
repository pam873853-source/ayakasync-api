const { api, toast, renderJson } = window.Ayaka;
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

const renderRedeem = (container, data) => {
  if (!container) return;
  container.innerHTML = `<div class="card"><p>Kode berhasil digunakan</p><p>Diskon: ${data.discount_type === "PERCENTAGE" ? `${data.discount_value}%` : data.discount_value}</p><p>Harga sebelum diskon: ${data.amount_before}</p><p>Harga sesudah diskon: ${data.amount_after}</p><p>Discount amount: ${data.discount_amount}</p></div>`;
};

document.addEventListener("submit", async (event) => {
  const form = event.target.closest("[data-redeem-form]");
  if (!form) return;
  event.preventDefault();
  const result = form.querySelector("[data-redeem-result]");
  const code = form.querySelector("input[name=code]").value.trim();
  const planCode = form.querySelector("input[name=plan_code]")?.value.trim() || null;
  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
  try {
    const payload = await api("/api/redeem/validate", { method: "POST", body: JSON.stringify({ code, plan_code: planCode }) });
    renderRedeem(result, payload.data);
    toast("Kode diskon valid");
  } catch (error) {
    if (result) result.innerHTML = `<div class="error-state">${escapeHtml(error.message)}</div>`;
    toast(error.message, "error");
  } finally {
    button.disabled = false;
  }
});
