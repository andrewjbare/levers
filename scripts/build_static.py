"""Build the static, browser-only Leverage site into ``dist/``.

Usage (from the repository root)::

    python scripts/build_static.py [--out dist]

The output needs no Python server: the page's API requests are answered by
the engine running in Pyodide inside a Web Worker. Layout of ``dist/``::

    index.html       engine/web/static/index.html with api-shim.js loaded first
    api-shim.js      sends the page's /api/... fetches to the worker
    worker.js        loads Pyodide and the Python sources, answers requests
    py/manifest.json the Python files below, for the worker to fetch
    py/leverage/...  the engine package (from the engine submodule)
    py/web/...       web/server.py, whose GameState and routes are reused
    py/bridge.py     maps a request onto those routes
    .nojekyll        tells GitHub Pages to serve the files as they are

All URLs are relative, so the site works under a sub-path such as /leverage/.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engine"
SRC = ROOT / "src"

PYODIDE_VERSION = "0.29.5"
"""Pyodide release loaded from the jsdelivr CDN; its Python is 3.13, like the engine's."""

SHIM_TAG = '<script src="api-shim.js"></script>\n'
HEAD_END = "</head>"


def python_sources() -> dict[str, Path]:
    """Map each Python file's path under ``py/`` to its source file."""
    sources = {
        path.relative_to(ENGINE).as_posix(): path
        for path in sorted((ENGINE / "leverage").rglob("*.py"))
    }
    for name in ("web/__init__.py", "web/server.py"):
        sources[name] = ENGINE / name
    sources["bridge.py"] = SRC / "bridge.py"
    return sources


def page_html() -> str:
    """The engine's page with the API shim loaded before the page's own script."""
    html = (ENGINE / "web" / "static" / "index.html").read_text(encoding="utf-8")
    if html.count(HEAD_END) != 1:
        raise SystemExit(f"expected exactly one {HEAD_END} in the engine's index.html")
    return html.replace(HEAD_END, SHIM_TAG + HEAD_END)


def build(out: Path) -> None:
    """Write the complete static site to ``out``, replacing what was there."""
    if not (ENGINE / "leverage").is_dir():
        raise SystemExit("engine/ is empty: run `git submodule update --init`")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    (out / "index.html").write_text(page_html(), encoding="utf-8")
    shutil.copyfile(SRC / "api-shim.js", out / "api-shim.js")
    worker = (SRC / "worker.js").read_text(encoding="utf-8")
    (out / "worker.js").write_text(
        worker.replace("__PYODIDE_VERSION__", PYODIDE_VERSION), encoding="utf-8"
    )

    sources = python_sources()
    for name, source in sources.items():
        target = out / "py" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    (out / "py" / "manifest.json").write_text(json.dumps(sorted(sources)), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    """Parse arguments and build."""
    parser = argparse.ArgumentParser(description="Build the static Leverage site.")
    parser.add_argument("--out", type=Path, default=ROOT / "dist", help="output folder")
    args = parser.parse_args(argv)
    build(args.out)
    print(f"Built {args.out}")


if __name__ == "__main__":
    main()
