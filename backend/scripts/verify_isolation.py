"""Run tenant isolation and client-visibility checks against the live API."""

import sys

import httpx

BASE = "http://localhost:8000/api"
ADMIN_EMAIL = "admin@pixelstudio.test"
CLIENT_EMAIL = "client@example.com"
PASSWORD = "password123"


def _session(client: httpx.Client, email: str, ctx: dict) -> str:
    res = client.post(
        "/auth/session",
        json={
            "email": email,
            "context_type": ctx["context_type"],
            "agency_id": ctx["agency_id"],
            "membership_id": ctx.get("membership_id"),
            "client_id": ctx.get("client_id"),
        },
    )
    res.raise_for_status()
    return res.json()["access_token"]


def main() -> int:
    client = httpx.Client(base_url=BASE, timeout=10)

    login = client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": PASSWORD})
    login.raise_for_status()
    contexts = login.json()["contexts"]
    pixel = next(c for c in contexts if c["agency_name"] == "Pixel Studio")
    admin_ctx = {
        "context_type": "agency",
        "agency_id": pixel["agency_id"],
        "membership_id": pixel["membership_id"],
    }
    admin_headers = {"Authorization": f"Bearer {_session(client, ADMIN_EMAIL, admin_ctx)}"}

    projects = client.get("/projects", headers=admin_headers)
    projects.raise_for_status()
    assert all(p["agency_id"] == pixel["agency_id"] for p in projects.json()), "Cross-tenant project leak"

    client_login = client.post("/auth/login", json={"email": CLIENT_EMAIL, "password": PASSWORD})
    client_login.raise_for_status()
    acme = next(c for c in client_login.json()["contexts"] if c.get("client_name") == "Acme Corp")
    client_ctx = {
        "context_type": "client",
        "agency_id": acme["agency_id"],
        "client_id": acme["client_id"],
    }
    client_headers = {"Authorization": f"Bearer {_session(client, CLIENT_EMAIL, client_ctx)}"}

    for project in client.get("/projects", headers=client_headers).json():
        tasks = client.get(f"/projects/{project['id']}/tasks", headers=client_headers).json()
        assert all(not t["is_internal"] for t in tasks), "Internal task visible to client"

        search = client.get(
            f"/projects/{project['id']}/tasks",
            params={"search": "QA"},
            headers=client_headers,
        )
        search.raise_for_status()
        assert all(not t["is_internal"] for t in search.json()), "Internal task leaked via search"

        dash = client.get(f"/projects/{project['id']}/dashboard", headers=client_headers)
        dash.raise_for_status()
        assert dash.json()["visible_task_count"] == len(tasks), "Dashboard count mismatch for client"

    create = client.post(
        f"/projects/{projects.json()[0]['id']}/tasks",
        json={"title": "Client task", "status": "todo", "priority": "medium"},
        headers=client_headers,
    )
    assert create.status_code == 403, "Client should not create tasks"

    print("Isolation script passed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Isolation script failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
