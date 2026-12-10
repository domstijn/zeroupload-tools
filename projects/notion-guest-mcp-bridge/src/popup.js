import { requireProFeature, verifyLicense } from "./license_client.js";

const DEFAULT_PRODUCT_ID = "prod_VfX0l5vMdU7VO6,prod_VeW6IYwGyYJkPv";

const previewEl = document.getElementById("context-preview");
const redactEl = document.getElementById("redact-pii");
const licenseKeyEl = document.getElementById("license-key");
const tierBadgeEl = document.getElementById("tier-badge");
const statusEl = document.getElementById("status");

function setStatus(msg) {
  statusEl.textContent = msg;
}

async function refreshTierBadge() {
  const pro = await requireProFeature("guest_mcp_pack");
  if (pro.allowed) {
    tierBadgeEl.textContent = "Pro Active";
    tierBadgeEl.classList.add("pro");
  } else {
    tierBadgeEl.textContent = "Free Tier (3/day)";
    tierBadgeEl.classList.remove("pro");
  }
}

function sendExtractMessage(tabId) {
  return new Promise((resolve) => {
    chrome.tabs.sendMessage(tabId, { type: "EXTRACT_GUEST_PAGE" }, (page) => {
      if (chrome.runtime.lastError || !Array.isArray(page?.blocks)) {
        resolve(null);
        return;
      }
      resolve(page);
    });
  });
}

function isRestrictedBrowserUrl(url = "") {
  return /^(?:chrome|chrome-extension|edge|about):/i.test(url) ||
    /^https:\/\/(?:chrome\.google\.com|chromewebstore\.google\.com)\/webstore/i.test(url);
}

async function withActiveNotionPage(callback) {
  if (!chrome?.tabs?.query) return;
  const [tab] = await new Promise((resolve) => {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => resolve(tabs || []));
  });
  if (!tab?.id) return setStatus("No active browser tab found.");
  if (isRestrictedBrowserUrl(tab.url || "")) {
    return setStatus("Switch to an open Notion tab (notion.so or *.notion.site) first.");
  }

  let page = await sendExtractMessage(tab.id);
  if (!page && chrome?.scripting?.executeScript) {
    try {
      await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["src/content.js"] });
      page = await sendExtractMessage(tab.id);
    } catch {
      // Tab origin blocked or not yet loaded; fall through to actionable guidance.
    }
  }

  if (!Array.isArray(page?.blocks)) {
    setStatus("Could not attach to this tab. Open a Notion page (notion.so or *.notion.site), refresh it once, and try again.");
    return;
  }
  callback(page);
}

document.getElementById("extract-btn")?.addEventListener("click", () => {
  withActiveNotionPage((page) => {
    chrome.runtime.sendMessage(
      { type: "PACK_ACTIVE_PAGE", page, redactPii: Boolean(redactEl?.checked) },
      (res) => {
        if (res?.ok && res.markdown) previewEl.value = res.mcpContextJson || res.markdown;
        setStatus(res?.message || res?.error || "Done");
      }
    );
  });
});

document.getElementById("copy-btn")?.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(previewEl.value || "");
    setStatus("Copied context pack to clipboard.");
  } catch {
    setStatus("Select text and copy manually.");
  }
});

document.getElementById("queue-btn")?.addEventListener("click", () => {
  withActiveNotionPage((page) => {
    chrome.runtime.sendMessage({ type: "QUEUE_GUEST_PAGE", page }, (res) => {
      setStatus(res?.message || res?.error || "Done");
    });
  });
});

document.getElementById("export-btn")?.addEventListener("click", () => {
  chrome.runtime.sendMessage(
    { type: "EXPORT_QUEUE", redactPii: Boolean(redactEl?.checked), clear: false },
    (res) => {
      if (res?.ok && (res.mcpContextJson || res.markdown)) {
        previewEl.value = res.mcpContextJson || res.markdown;
      }
      setStatus(res?.message || res?.error || "Done");
    }
  );
});

document.getElementById("activate-btn")?.addEventListener("click", async () => {
  const key = licenseKeyEl.value.trim();
  setStatus("Validating Stripe Pro license...");
  const res = await verifyLicense({ key, provider: "stripe", productId: DEFAULT_PRODUCT_ID });
  await refreshTierBadge();
  setStatus(res.valid ? "Pro license activated!" : res.reason);
});

refreshTierBadge();
