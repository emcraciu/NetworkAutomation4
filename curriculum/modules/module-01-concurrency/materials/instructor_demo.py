"""Instructor demo — concurrent SSH + concurrent pings vs sequential.

Runs against real lab nodes by default (inventory.yaml + netmiko), or
offline against mock_devices.py with --mock. Shows wall-clock timing for:

  1. Sequential 'show ip interface brief' on N nodes
  2. Thread-pool fan-out of the same work
  3. asyncio fan-out (to_thread) of the same work
  4. Concurrent local pings (subprocess) vs sequential pings

Usage:
    python3 instructor_demo.py            # real devices (inventory.yaml)
    python3 instructor_demo.py --mock     # offline mock devices
    python3 instructor_demo.py --mock --nodes 3

Synthetic credentials only; isolated lab only.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from common import Timer, load_inventory

try:
    import yaml  # noqa: F401
except ImportError:
    print("Missing PyYAML. Run: pip install -r requirements.txt")
    sys.exit(1)

MOCK_INVENTORY = {
    "nodes": [
        {"name": f"mock{i}", "host": "127.0.0.1", "loopback": f"{i}.{i}.{i}.{i}"}
        for i in range(1, 4)
    ],
    "settings": {},
}


def _connector(mock: bool):
    if mock:
        import mock_devices

        return mock_devices.simulate_connect
    from common import connect_ssh

    return connect_ssh


def show_interfaces(node: dict, settings: dict, connect) -> dict:
    """One unit of work: connect, run a show command, disconnect."""
    try:
        conn = connect(node, settings)
        out = conn.send_command("show ip interface brief")
        conn.disconnect()
        return {"name": node["name"], "ok": True, "detail": out.splitlines()[0][:40]}
    except Exception as exc:  # demo shows failures gracefully
        return {"name": node["name"], "ok": False, "detail": str(exc)[:60]}


def run_sequential(nodes, settings, connect):
    with Timer() as t:
        results = [show_interfaces(n, settings, connect) for n in nodes]
    return t.elapsed, results


def run_threads(nodes, settings, connect):
    with Timer() as t:
        with ThreadPoolExecutor(max_workers=len(nodes)) as ex:
            results = list(ex.map(lambda n: show_interfaces(n, settings, connect), nodes))
    return t.elapsed, results


def run_asyncio(nodes, settings, connect):
    import asyncio

    async def _all():
        return await asyncio.gather(
            *(asyncio.to_thread(show_interfaces, n, settings, connect) for n in nodes)
        )

    with Timer() as t:
        results = asyncio.run(_all())
    return t.elapsed, results


def ping_targets(mock: bool) -> list[str]:
    if mock:
        return ["127.0.0.1", "::1", "localhost"]
    inv = load_inventory()
    return [n["host"] for n in inv["nodes"]]


def pings_sequential(targets):
    with Timer() as t:
        for tgt in targets:
            subprocess.run(
                ["ping", "-c", "1", "-W", "1", tgt],
                capture_output=True, text=True,
            )
    return t.elapsed


def pings_concurrent(targets):
    with Timer() as t:
        with ThreadPoolExecutor(max_workers=len(targets)) as ex:
            list(ex.map(
                lambda tgt: subprocess.run(
                    ["ping", "-c", "1", "-W", "1", tgt],
                    capture_output=True, text=True,
                ),
                targets,
            ))
    return t.elapsed


def report(label, elapsed, results=None):
    print(f"\n{label}: {elapsed:.2f} s")
    if results:
        for r in results:
            mark = "OK " if r["ok"] else "FAIL"
            print(f"   [{mark}] {r['name']}: {r['detail']}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mock", action="store_true",
                    help="use offline mock devices instead of real nodes")
    ap.add_argument("--nodes", type=int, default=3,
                    help="number of mock nodes (default 3)")
    args = ap.parse_args()

    if args.mock:
        inv = {"nodes": MOCK_INVENTORY["nodes"][: args.nodes], "settings": {}}
        connect = _connector(mock=True)
    else:
        inv = load_inventory()
        connect = _connector(mock=False)
    nodes, settings = inv["nodes"], inv.get("settings", {})

    print(f"Demo on {len(nodes)} nodes ({'mock' if args.mock else 'real devices'})")

    seq_t, _ = run_sequential(nodes, settings, connect)
    report("1. Sequential SSH show", seq_t)

    thr_t, thr_r = run_threads(nodes, settings, connect)
    report("2. Thread-pool SSH show", thr_t, thr_r)

    aio_t, aio_r = run_asyncio(nodes, settings, connect)
    report("3. asyncio SSH show", aio_t, aio_r)

    print(f"\nSpeedup (threads vs sequential): {seq_t / max(thr_t, 1e-9):.1f}x")
    print(f"Speedup (asyncio vs sequential): {seq_t / max(aio_t, 1e-9):.1f}x")

    targets = ping_targets(args.mock)
    print(f"\nPing fan-out to {len(targets)} targets:")
    report("4a. Sequential pings", pings_sequential(targets))
    report("4b. Concurrent pings", pings_concurrent(targets))


if __name__ == "__main__":
    main()
