# Leverage in the browser

A static, server-free build of [Leverage](engine/README.md), meant for GitHub
Pages at `https://andrewjbare.com/leverage/`.

The game engine is not ported: the Python code in `engine/` (a git submodule
of the server-based Leverage repo) runs in the browser with
[Pyodide](https://pyodide.org) (CPython compiled to WebAssembly), inside a Web
Worker so the board stays responsive while a computer opponent thinks. The
page is the engine's own `web/static/index.html`, unchanged.

## How it works

| File | Role |
|------|------|
| `engine/` | Submodule: the `leverage` package, `web/server.py` and `web/static/index.html`, used as they are |
| `src/api-shim.js` | Loaded before the page's script; wraps `fetch` so `/api/...` requests go to the worker and come back as normal `Response`s |
| `src/worker.js` | Loads Pyodide from jsdelivr, copies the Python files into its file system, answers requests in order |
| `src/bridge.py` | Runs a request through `web.server.API_ROUTES`, the same routes and `GameState` the HTTP server uses, so answers and error messages match |
| `scripts/build_static.py` | Writes `dist/` (all URLs relative, so it works under `/leverage/`) |
| `.github/workflows/pages.yml` | Runs the engine's and this repo's tests, builds `dist/`, deploys it to Pages |

The first visit downloads Pyodide (about 10 MB, then cached); a note at the
bottom of the page shows until the engine is ready.

## Build and try it locally

```bash
git submodule update --init
python3 -m venv .venv && .venv/bin/pip install pytest mypy ruff
.venv/bin/python scripts/build_static.py
mkdir -p /tmp/site && ln -sfn "$PWD/dist" /tmp/site/leverage
python3 -m http.server 8765 --directory /tmp/site   # open http://localhost:8765/leverage/
```

## Check

```bash
.venv/bin/pytest && .venv/bin/mypy src scripts tests && .venv/bin/ruff check .
```

## Updating the engine

The static site plays whatever engine commit the submodule points at:

```bash
git -C engine pull origin main
git add engine && git commit -m "Update engine"
```

`src/bridge.py` relies on `web.server` exposing `API_ROUTES` and
`BadRequestError`, and the build relies on `web/static/index.html` calling the
API with `fetch("/api/...")`; the tests here fail if either changes.

## Speed in the browser

Pyodide is slower than CPython, so the time-limited opponents (Deep Search and
Invader, one second per move) search less deeply in the browser. Their
behaviour is otherwise unchanged. See the measurements below.

Measured on an Apple-silicon Mac (Invader vs Deep Search, the first 40 moves
of one game, one second per move):

| | Depth 2 | Depth 1 | Depth 1 unfinished |
|---|---|---|---|
| CPython 3.13 | 40 of 40 moves | — | — |
| Pyodide 0.29.5 (Python 3.13.2) | 19 of 40 | 19 of 40 | 2 of 40 |

So in the browser they usually see one move fewer than on the server: about
half their moves look at the reply (depth 2) and the rest look only at their
own move. Neither reached depth 4 in these opening moves on either runtime.
