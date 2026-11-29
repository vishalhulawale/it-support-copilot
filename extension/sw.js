// Service worker (background). Its jobs:
//  1. Toolbar icon click -> open the side panel AND get a tab-capture stream ID for that tab.
//     (Chrome only allows tabCapture after the user "invokes" the extension, e.g. this click.)
//  2. Create the single offscreen document, where audio capture actually runs.

const OFFSCREEN_URL = "offscreen.html";
let creating = null; // shared promise so two callers don't create the document twice

async function ensureOffscreen() {
  const existing = await chrome.runtime.getContexts({
    contextTypes: ["OFFSCREEN_DOCUMENT"],
    documentUrls: [chrome.runtime.getURL(OFFSCREEN_URL)],
  });
  if (existing.length) return;
  if (!creating) {
    creating = chrome.offscreen.createDocument({
      url: OFFSCREEN_URL,
      reasons: ["USER_MEDIA"],
      justification: "Capture the call tab audio and the microphone for live transcription.",
    }).finally(() => { creating = null; });
  }
  await creating;
}

chrome.action.onClicked.addListener(async (tab) => {
  // sidePanel.open must run synchronously inside the click (user gesture), so no await before it.
  chrome.sidePanel.open({ tabId: tab.id });
  try {
    const streamId = await chrome.tabCapture.getMediaStreamId({ targetTabId: tab.id });
    await ensureOffscreen();
    await chrome.runtime.sendMessage({ target: "offscreen", type: "arm", streamId, tabTitle: tab.title });
  } catch (e) {
    chrome.runtime.sendMessage({ target: "panel", type: "status", level: "error",
      text: `Tab capture failed: ${e.message}` }).catch(() => {});
  }
});

// The panel asks for the offscreen document before Replay mode (no tab capture needed).
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.target === "sw" && msg.type === "ensureOffscreen") {
    ensureOffscreen().then(() => sendResponse({ ok: true }), (e) => sendResponse({ ok: false, error: e.message }));
    return true; // keep the channel open for the async response
  }
});
