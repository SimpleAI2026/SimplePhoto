const EDITOR_PATH = "editor/index.html";
const WINDOW_WIDTH = 1280;
const WINDOW_HEIGHT = 800;

function editorUrl(query = "") {
  return chrome.runtime.getURL(EDITOR_PATH) + query;
}

function isEditorUrl(url) {
  const base = chrome.runtime.getURL(EDITOR_PATH);
  return url === base || url.startsWith(`${base}?`) || url.startsWith(`${base}#`);
}

async function findEditorWindowId() {
  if (typeof chrome.runtime.getContexts !== "function") {
    return undefined;
  }
  // Own extension pages only; no extra permission required.
  const contexts = await chrome.runtime.getContexts({});
  for (const ctx of contexts) {
    const url = ctx.documentUrl || "";
    if (isEditorUrl(url) && Number.isInteger(ctx.windowId) && ctx.windowId >= 0) {
      return ctx.windowId;
    }
  }
  return undefined;
}

async function openEditor(query = "") {
  const url = editorUrl(query);
  // A query string (deep link) must load in a new window so it is applied.
  // Otherwise focus the existing SimplePhoto window when we can see it.
  if (!query) {
    const existing = await findEditorWindowId();
    if (existing !== undefined) {
      await chrome.windows.update(existing, { focused: true });
      return;
    }
  }
  await chrome.windows.create({
    url,
    type: "popup",
    width: WINDOW_WIDTH,
    height: WINDOW_HEIGHT,
    focused: true,
  });
}

chrome.action.onClicked.addListener(() => {
  openEditor().catch(console.error);
});

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg?.type === "open-editor") {
    openEditor(msg.query || "")
      .then(() => sendResponse({ ok: true }))
      .catch((e) => sendResponse({ ok: false, error: String(e) }));
    return true;
  }
});
