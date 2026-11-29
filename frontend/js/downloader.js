const { api, toast, renderJson } = window.Ayaka;
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

document.addEventListener("submit", async (event) => {
  const form = event.target.closest("[data-downloader-form]");
  if (!form) return;
  event.preventDefault();
  const result = form.querySelector("[data-result]");
  const loading = form.querySelector("[data-loading]");
  const button = form.querySelector("button[type=submit]");
  const url = form.querySelector("input[name=url]").value.trim();
  const apiKey = document.querySelector("[data-api-key-input]")?.value.trim() || window.prompt("X-API-Key", "") || "";
  loading.hidden = false;
  button.disabled = true;
  result.innerHTML = "";
  try {
    const service = form.dataset.service;
    const payload = form.dataset.kind === "GET"
      ? await api(`${service}?url=${encodeURIComponent(url)}`, { headers: { "X-API-Key": apiKey } })
      : await api(service, { method: "POST", headers: { "X-API-Key": apiKey }, body: JSON.stringify({ url }) });
    renderJson(result, payload);
    toast("Permintaan diproses");
  } catch (error) {
    result.innerHTML = `<div class="error-state"><strong>Error</strong><span>${escapeHtml(error.message)}</span></div>`;
    toast(error.message, "error");
  } finally {
    loading.hidden = true;
    button.disabled = false;
  }
});
