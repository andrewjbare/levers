// Serve the game's /api/... requests from a Pyodide worker instead of a server.
//
// The page (engine/web/static/index.html, used unchanged) talks to the game
// only through fetch("/api/..."). This script, loaded before the page's own
// script, wraps window.fetch: API requests go to worker.js and come back as
// ordinary Response objects with the status and JSON the Python server would
// have sent. Every other request goes to the real fetch.

(() => {
  const worker = new Worker("worker.js");
  const pending = new Map();
  let nextId = 0;
  let loaded = false;

  /** A note at the top of the page while Python downloads (a few seconds on first visit). */
  const notice = document.createElement("div");
  notice.textContent = "Loading the game engine…";
  notice.style.cssText = "position:fixed;inset:auto 0 0 0;padding:8px;text-align:center;" +
    "background:#1d2024;color:#e8e3d6;font-family:Georgia,serif;border-top:1px solid #393e46;z-index:99";
  document.addEventListener("DOMContentLoaded", () => { if (!loaded) document.body.append(notice); });

  worker.onmessage = ({ data: { id, status, data, error } }) => {
    const resolve = pending.get(id);
    pending.delete(id);
    if (!loaded) { loaded = true; notice.remove(); }
    if (error !== undefined) {
      notice.textContent = `The game engine failed to load: ${error}`;
      document.body.append(notice);
      resolve(jsonResponse(500, { error }));
    } else {
      resolve(jsonResponse(status, data));
    }
  };

  const jsonResponse = (status, data) =>
    new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });

  const realFetch = window.fetch.bind(window);

  window.fetch = (input, init = {}) => {
    const url = new URL(typeof input === "string" ? input : input.url, location.href);
    if (url.origin !== location.origin || !url.pathname.startsWith("/api/")) {
      return realFetch(input, init);
    }
    const id = nextId++;
    const body = typeof init.body === "string" ? init.body : null;
    return new Promise((resolve) => {
      pending.set(id, resolve);
      worker.postMessage({ id, method: (init.method || "GET").toUpperCase(), path: url.pathname, body });
    });
  };
})();
