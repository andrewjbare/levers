"""The in-browser bridge answers like the HTTP server."""

import json
from typing import Any

from bridge import handle


def call(method: str, path: str, body: Any = None) -> tuple[int, Any]:
    """Send one request through the bridge and decode the answer."""
    answer = json.loads(handle(method, path, None if body is None else json.dumps(body)))
    return answer["status"], answer["data"]


def test_state_and_move() -> None:
    status, snapshot = call("POST", "/api/new", {"orange": "max_torque"})
    assert status == 200
    assert snapshot["controllers"] == {"blue": "human", "orange": "max_torque"}

    status, snapshot = call("POST", "/api/move", {"path": snapshot["legal_moves"][0]["path"]})
    assert status == 200
    assert snapshot["plies"] == 1

    status, snapshot = call("POST", "/api/computer-move")
    assert status == 200
    assert snapshot["plies"] == 2

    status, snapshot = call("POST", "/api/undo")
    assert (status, snapshot["plies"]) == (200, 0)

    status, snapshot = call("GET", "/api/state")
    assert (status, snapshot["plies"]) == (200, 0)


def test_bad_request_keeps_the_servers_message() -> None:
    call("POST", "/api/new")
    status, data = call("POST", "/api/undo")
    assert (status, data) == (400, {"error": "there is no move to undo"})


def test_unknown_route_and_malformed_json() -> None:
    assert call("GET", "/api/nothing") == (404, {"error": "no route for GET /api/nothing"})
    answer = json.loads(handle("POST", "/api/move", "{not json"))
    assert answer["status"] == 400
    assert answer["data"]["error"].startswith("malformed JSON")


def test_every_engine_route_is_reachable() -> None:
    from web.server import API_ROUTES

    call("POST", "/api/new")
    for method, path in API_ROUTES:
        status, _ = call(method, path, {"path": [], "ply": 0})
        assert status != 404, path
