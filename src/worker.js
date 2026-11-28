// Web Worker that runs the Leverage engine in Pyodide (Python on WebAssembly).
//
// Running Python here rather than on the page keeps the board responsive
// while a computer opponent thinks. Messages in:  {id, method, path, body}
// (body is JSON text or null). Messages out: {id, status, data} with the
// same status and JSON the Python server would send, or {id, error} if the
// worker itself failed (for example, Pyodide did not load).
//
// Every URL is relative to this script, so the site works under any path,
// such as /leverage/ on GitHub Pages.

const PYODIDE_VERSION = "__PYODIDE_VERSION__";  // filled in by scripts/build_static.py
const PYODIDE_URL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;
const APP_DIR = "/home/pyodide/app";

importScripts(`${PYODIDE_URL}pyodide.js`);

/** Load Pyodide, copy the Python sources into its file system, import the bridge. */
async function start() {
  const pyodide = await loadPyodide({ indexURL: PYODIDE_URL });
  const files = await (await fetch("py/manifest.json")).json();
  await Promise.all(files.map(async (name) => {
    const res = await fetch(`py/${name}`);
    if (!res.ok) throw new Error(`could not load py/${name}: ${res.status}`);
    const target = `${APP_DIR}/${name}`;
    pyodide.FS.mkdirTree(target.slice(0, target.lastIndexOf("/")));
    pyodide.FS.writeFile(target, await res.text());
  }));
  pyodide.runPython(`import sys; sys.path.insert(0, ${JSON.stringify(APP_DIR)})`);
  return pyodide.pyimport("bridge").handle;
}

const ready = start();

// Requests are answered one at a time, in order, like the single-game server.
let queue = Promise.resolve();

self.onmessage = ({ data: { id, method, path, body } }) => {
  queue = queue.then(async () => {
    try {
      const handle = await ready;
      const { status, data } = JSON.parse(handle(method, path, body));
      self.postMessage({ id, status, data });
    } catch (err) {
      self.postMessage({ id, error: String(err && err.message ? err.message : err) });
    }
  });
};
