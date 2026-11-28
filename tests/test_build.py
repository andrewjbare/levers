"""The static build contains everything the worker and page need."""

import json
from pathlib import Path

from scripts.build_static import PYODIDE_VERSION, build


def test_build_writes_a_self_contained_site(tmp_path: Path) -> None:
    out = tmp_path / "dist"
    build(out)

    html = (out / "index.html").read_text()
    assert html.index('<script src="api-shim.js">') < html.index("<script>")
    assert (out / ".nojekyll").exists()
    assert f'PYODIDE_VERSION = "{PYODIDE_VERSION}"' in (out / "worker.js").read_text()

    manifest = json.loads((out / "py" / "manifest.json").read_text())
    assert {"bridge.py", "web/server.py", "leverage/__init__.py"} <= set(manifest)
    assert all((out / "py" / name).is_file() for name in manifest)


def test_urls_are_relative(tmp_path: Path) -> None:
    out = tmp_path / "dist"
    build(out)
    assert 'new Worker("worker.js")' in (out / "api-shim.js").read_text()
    assert 'fetch("py/manifest.json")' in (out / "worker.js").read_text()
