"""Answer the game's JSON API inside the browser, with no HTTP server.

The page's API requests are sent to a Web Worker running Pyodide, and the
worker calls :func:`handle` with the same method, path and JSON body the page
would have sent to ``python -m web.server``. The answer comes from the engine's
own route table (``web.server.API_ROUTES``) and game holder, so routes, game
state and error messages match the server exactly. The engine is a git
submodule (``engine/``) and is used unchanged.

JSON text crosses the JavaScript/Python boundary in both directions, which
keeps the worker free of Pyodide proxy objects.
"""

from __future__ import annotations

import json
from typing import Any

from web.server import API_ROUTES, BadRequestError


def dispatch(method: str, path: str, body: Any) -> tuple[int, Any]:
    """Run the route for ``(method, path)`` on the parsed JSON ``body``.

    Returns:
        The HTTP status the server would send (200, 400 or 404) and the JSON
        response object, ``{"error": ...}`` for a failure.
    """
    handler = API_ROUTES.get((method, path))
    if handler is None:
        return 404, {"error": f"no route for {method} {path}"}
    try:
        return 200, handler(body)
    except BadRequestError as exc:
        return 400, {"error": str(exc)}


def handle(method: str, path: str, body_json: str | None) -> str:
    """Answer one API request given as JSON text.

    Args:
        method: ``"GET"`` or ``"POST"``.
        path: the route, e.g. ``"/api/move"``.
        body_json: the request body as JSON text; None or blank means no body.

    Returns:
        JSON text of ``{"status": int, "data": object}``.
    """
    try:
        body = json.loads(body_json) if body_json and body_json.strip() else None
    except json.JSONDecodeError as exc:
        status, data = 400, {"error": f"malformed JSON: {exc}"}
    else:
        status, data = dispatch(method, path, body)
    return json.dumps({"status": status, "data": data})
