"""03 — asyncio with HTTP: the real-world shape of concurrent automation.

Why HTTP: most network-automation APIs are HTTP-based — the GNS3 controller
API v3, RESTCONF on CSR1000v, the FDM REST API on FTDv (Modules 2, 5, 9).
Unlike SSH/netmiko (blocking, needs threads or to_thread), HTTP clients such
as aiohttp are natively asynchronous: every call is just an `await`.

This script fans out two realistic workloads concurrently:

  A. GNS3 API v3 — authenticate once (Bearer token), then query the status
     of every node in a project in parallel.
  B. RESTCONF — fetch an operational data path from every CSR1000v in
     parallel (Module 5 pattern, previewed here).

Modes:
    python3 03_asyncio_http.py --demo      # local mock servers (offline)
    python3 03_asyncio_http.py --gns3      # real GNS3 server (inventory.yaml)
    python3 03_asyncio_http.py --restconf  # real CSR1000v RESTCONF (inventory)

Credentials come from environment variables only:
    GNS3_USER / GNS3_PASS          — GNS3 per-user lab account (synthetic in lab)
    DEV_SSH_USER / DEV_SSH_PASS    — device credentials (synthetic in lab)

Safety: isolated lab only; TLS verification is relaxed ONLY for the lab's
self-signed device certificates (see ssl=False note in restconf_get).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import aiohttp

from common import Timer, get_credentials, load_inventory


# --------------------------------------------------------------------------
# Workload A — GNS3 API v3: auth once, then parallel node-status queries
# --------------------------------------------------------------------------

async def gns3_auth(session: aiohttp.ClientSession, base: str,
                    user: str, password: str) -> str:
    """POST /v3/access/users/authenticate -> access token (Module 2 pattern).

    API v3 returns {"access_token": ..., "token_type": "bearer"}; the token
    is then sent as an Authorization: Bearer header (NOT X-Auth-Token, which
    was the v2-era header).
    """
    payload = {"username": user, "password": password}
    async with session.post(f"{base}/v3/access/users/authenticate",
                            json=payload) as resp:
        resp.raise_for_status()
        data = await resp.json()
    token = data.get("access_token") or data.get("token", "")
    if not token:
        raise SystemExit(f"GNS3 auth returned no access_token: {data!r}")
    return token


async def gns3_node_status(session: aiohttp.ClientSession, base: str,
                           token: str, project_id: str, node: dict) -> dict:
    """GET one project's node list; the token is reused across all calls."""
    headers = {"Authorization": f"Bearer {token}"}
    url = f"{base}/v3/projects/{project_id}/nodes"
    async with session.get(url, headers=headers) as resp:
        resp.raise_for_status()
        nodes = await resp.json()
    for n in nodes:
        if n.get("name") == node["name"]:
            return {"name": node["name"], "ok": True,
                    "detail": f"status={n.get('status', '?')}"}
    return {"name": node["name"], "ok": False, "detail": "node not found"}


async def run_gns3_workload(base: str, project_id: str,
                            nodes: list[dict]) -> list[dict]:
    user, password = os.environ.get("GNS3_USER", ""), os.environ.get("GNS3_PASS", "")
    if not user:
        raise SystemExit("GNS3_USER/GNS3_PASS not set (see module README).")
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        token = await gns3_auth(session, base, user, password)
        print(f"GNS3 auth OK; querying {len(nodes)} node statuses in parallel")
        return await asyncio.gather(
            *(gns3_node_status(session, base, token, project_id, n) for n in nodes)
        )


# --------------------------------------------------------------------------
# Workload B — RESTCONF on CSR1000v: parallel operational-data reads
# --------------------------------------------------------------------------

async def restconf_get(session: aiohttp.ClientSession, node: dict,
                       path: str, user: str, password: str) -> dict:
    """GET /restconf/data/<path> over HTTPS.

    Lab-only: ssl=False because CSR1000v uses self-signed certificates in
    the isolated lab. Never do this outside an authorized lab.
    """
    url = f"https://{node['host']}/restconf/data/{path}"
    try:
        async with session.get(url, auth=aiohttp.BasicAuth(user, password),
                               ssl=False) as resp:
            resp.raise_for_status()
            body = await resp.text()
            return {"name": node["name"], "ok": True,
                    "detail": f"{len(body)} bytes from /restconf/data/{path}"}
    except Exception as exc:
        return {"name": node["name"], "ok": False,
                "detail": f"{type(exc).__name__}: {exc}"}


async def run_restconf_workload(nodes: list[dict], path: str) -> list[dict]:
    user, password = get_credentials()
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        print(f"RESTCONF: fetching '{path}' on {len(nodes)} devices in parallel")
        return await asyncio.gather(
            *(restconf_get(session, n, path, user, password) for n in nodes)
        )


# --------------------------------------------------------------------------
# Demo mode — local mock GNS3/RESTCONF server (offline teaching)
# --------------------------------------------------------------------------

class _MockHandler(BaseHTTPRequestHandler):
    """Tiny mock of the GNS3 API v3 and RESTCONF endpoints used above."""

    def log_message(self, *args):  # keep demo output clean
        pass

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path == "/v3/access/users/authenticate":
            length = int(self.headers.get("Content-Length", 0))
            self.rfile.read(length)
            time.sleep(0.5)  # simulate auth latency
            # Same response shape as the real API v3 endpoint.
            self._send(200, {"access_token": "mock-token", "token_type": "bearer"})
        else:
            self._send(404, {"error": "not found"})

    def do_GET(self):
        time.sleep(0.5)  # simulate per-request latency
        if self.path == "/v3/projects/mock-project/nodes":
            self._send(200, [
                {"name": "csr1", "status": "started"},
                {"name": "csr2", "status": "started"},
                {"name": "csr3", "status": "started"},
            ])
        else:
            self._send(200, {"data": {"mock": True, "path": self.path}})


def start_mock_server() -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _MockHandler)
    host, port = server.server_address
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://{host}:{port}"


async def _sequential_gns3(base: str, nodes: list[dict]) -> list[dict]:
    """Same calls, but one at a time — the timing baseline for the demo."""
    user, password = os.environ["GNS3_USER"], os.environ["GNS3_PASS"]
    timeout = aiohttp.ClientTimeout(total=30)
    out = []
    async with aiohttp.ClientSession(timeout=timeout) as session:
        token = await gns3_auth(session, base, user, password)
        for n in nodes:
            out.append(await gns3_node_status(session, base, token,
                                              "mock-project", n))
    return out


def demo() -> None:
    server, base = start_mock_server()
    try:
        nodes = [{"name": f"csr{i}", "host": "127.0.0.1"} for i in range(1, 4)]
        os.environ.setdefault("GNS3_USER", "lab-synthetic-user")
        os.environ.setdefault("GNS3_PASS", "lab-synthetic-password")

        with Timer() as t:
            results = asyncio.run(run_gns3_workload(base, "mock-project", nodes))
        print(f"\nGNS3 parallel workload (mock): {t.elapsed:.2f} s")
        for r in results:
            print(f"  [{'OK ' if r['ok'] else 'FAIL'}] {r['name']}: {r['detail']}")

        with Timer() as t:
            asyncio.run(_sequential_gns3(base, nodes))
        print(f"Sequential comparison:         {t.elapsed:.2f} s")
        print("\nDemo note: RESTCONF on real devices is HTTPS with a self-signed")
        print("cert (ssl=False is lab-only); the mock here speaks plain HTTP.")
    finally:
        server.shutdown()


# --------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(
        description="asyncio + HTTP concurrency example (GNS3 API v3 / RESTCONF)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true",
                      help="run against local mock servers (offline)")
    mode.add_argument("--gns3", action="store_true",
                      help="query the real GNS3 server (needs inventory.yaml)")
    mode.add_argument("--restconf", action="store_true",
                      help="query RESTCONF on the real CSR1000v nodes")
    ap.add_argument("--gns3-url", default=os.environ.get("GNS3_URL", ""),
                    help="GNS3 server base URL, e.g. https://gns3-lab:443")
    ap.add_argument("--project", default=os.environ.get("GNS3_PROJECT", ""),
                    help="GNS3 project id to query")
    ap.add_argument("--path", default="Cisco-IOS-XE-interfaces-oper:interfaces",
                    help="RESTCONF data path (default: interfaces operational)")
    args = ap.parse_args()

    if args.demo or not (args.gns3 or args.restconf):
        demo()
        return

    inv = load_inventory()
    nodes = inv["nodes"]
    if args.gns3:
        if not args.gns3_url or not args.project:
            raise SystemExit("--gns3 needs --gns3-url and --project "
                             "(or GNS3_URL / GNS3_PROJECT env vars).")
        with Timer() as t:
            results = asyncio.run(run_gns3_workload(args.gns3_url, args.project, nodes))
    else:
        with Timer() as t:
            results = asyncio.run(run_restconf_workload(nodes, args.path))

    print(f"\nRun finished in {t.elapsed:.2f} s")
    failures = 0
    for r in results:
        if not r["ok"]:
            failures += 1
        print(f"  [{'OK ' if r['ok'] else 'FAIL'}] {r['name']}: {r['detail']}")
    if results and failures == len(results):
        sys.exit(1)


if __name__ == "__main__":
    main()
