const { api, toast, renderEmpty, renderError, refreshCsrf } = window.Ayaka;
let currentPayment = null;
let proofUploaded = false;

const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
const money = (value, currency = "IDR") => new Intl.NumberFormat("id-ID", { style: "currency", currency }).format(Number(value || 0));

const planCard = (plan) => `<article class="card"><h2>${escapeHtml(plan.name)}</h2><p class="muted">${escapeHtml(plan.description || "")}</p><p><strong>${money(plan.price, plan.currency)}</strong></p><ul>${(plan.features || []).map((feature) => `<li>${escapeHtml(feature)}</li>`).join("")}</ul><p class="muted">Batas request: ${plan.request_limit ?? "atur admin"} · API Key: ${plan.max_api_keys ?? "atur admin"} · Masa aktif: ${plan.duration_days ?? "atur admin"}</p><button class="btn btn-primary btn-block" type="button" data-select-plan="${escapeHtml(plan.code)}">Pilih ${escapeHtml(plan.name)}</button></article>`;

const loadPlans = async () => {
  const container = document.querySelector("[data-plans]");
  if (!container) return;
  try {
    const payload = await api("/api/plans");
    const plans = payload.data || [];
    if (!plans.length) renderEmpty(container, "Tidak ada paket aktif");
    else container.innerHTML = plans.map(planCard).join("");
  } catch (error) {
    renderError(container, error.message);
  }
};

const showPayment = (payment) => {
  currentPayment = payment;
  proofUploaded = Boolean(payment.proofs?.length) || payment.status === "WAITING_VERIFICATION";
  let section = document.querySelector("[data-payment-section]");
  if (!section) {
    section = document.createElement("section");
    section.className = "section card";
    section.dataset.paymentSection = "";
    document.querySelector("[data-plans]")?.insertAdjacentElement("afterend", section);
  }
  section.innerHTML = `<h2>Detail pembayaran</h2><p>Order: <strong>${escapeHtml(payment.order_number)}</strong></p><p>Status: <span class="badge">${escapeHtml(payment.status)}</span></p><p>Total: <strong>${money(payment.amount, payment.currency)}</strong> · Diskon: ${money(payment.discount_amount, payment.currency)}</p>
    <form class="form" data-proof-form><label>Screenshot bukti pembayaran<input type="file" name="file" accept="image/png,image/jpeg,image/webp,application/pdf" required></label><button class="btn btn-primary" type="submit">Upload Bukti</button><img class="proof-preview" data-proof-preview alt="Preview bukti pembayaran" hidden></form>
    <button class="btn btn-primary btn-block" type="button" data-mark-paid ${proofUploaded ? "" : "disabled"}>Saya Sudah Bayar</button><div data-payment-result></div>`;
};

const selectPlan = async (planCode) => {
  await refreshCsrf();
  const redeemCode = document.querySelector("[data-redeem-form] input[name=code]")?.value.trim() || null;
  try {
    const payload = await api("/api/payments", { method: "POST", body: JSON.stringify({ plan_code: planCode, redeem_code: redeemCode }) });
    const redeemInput = document.querySelector("[data-redeem-form] input[name=plan_code]");
    if (redeemInput) redeemInput.value = planCode;
    showPayment(payload.data);
    toast("Pembayaran dibuat");
  } catch (error) {
    toast(error.message, "error");
  }
};

document.addEventListener("click", (event) => {
  const select = event.target.closest("[data-select-plan]");
  if (select) selectPlan(select.dataset.selectPlan);
  const paid = event.target.closest("[data-mark-paid]");
  if (paid && currentPayment) {
    api(`/api/payments/${currentPayment.id}/paid`, { method: "POST", body: "{}" })
      .then((payload) => { showPayment(payload.data); toast("Menunggu verifikasi admin"); })
      .catch((error) => toast(error.message, "error"));
  }
});

document.addEventListener("submit", async (event) => {
  const form = event.target.closest("[data-proof-form]");
  if (!form || !currentPayment) return;
  event.preventDefault();
  const file = form.querySelector("input[type=file]").files[0];
  if (!file) return;
  const data = new FormData();
  data.append("file", file);
  const preview = form.querySelector("[data-proof-preview]");
  if (file.type.startsWith("image/")) { preview.src = URL.createObjectURL(file); preview.hidden = false; }
  try {
    await api(`/api/payments/${currentPayment.id}/upload-proof`, { method: "POST", body: data });
    proofUploaded = true;
    const paidButton = document.querySelector("[data-mark-paid]");
    if (paidButton) paidButton.disabled = false;
    toast("Bukti pembayaran diunggah");
  } catch (error) {
    toast(error.message, "error");
  }
});

document.addEventListener("DOMContentLoaded", () => { loadPlans(); refreshCsrf(); });
