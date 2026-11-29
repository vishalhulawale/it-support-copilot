// Visible extension tab whose only job is to trigger Chrome's mic permission prompt.
// The grant is stored for the extension's origin, so the offscreen document can then use the mic.
document.getElementById("ask").addEventListener("click", async () => {
  const out = document.getElementById("result");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((t) => t.stop());
    out.textContent = "Done. You can close this tab and press Start again.";
  } catch (e) {
    out.textContent = `Not allowed (${e.name}). Check Chrome's site settings for this extension.`;
    out.className = "status error";
  }
});
