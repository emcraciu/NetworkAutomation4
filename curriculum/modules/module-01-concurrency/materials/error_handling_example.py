"""Error-handling workshop (worked example, instructor-led).

Scenario: one node in the batch has wrong credentials (or is unreachable).
Goal: the batch still completes for the healthy nodes and reports the bad
node as a PARTIAL FAILURE — never abort the whole run.

Mechanisms demonstrated:
  1. try/except per task (each device independent)
  2. concurrent.futures: exceptions surface at future.result()
  3. asyncio.gather(..., return_exceptions=True)
  4. asyncio.timeout() (Python 3.11+) for a per-task deadline
  5. Final per-device success/fail report + non-zero exit only if ALL fail

Usage:
    python3 error_handling_example.py            # real devices
    python3 error_handling_example.py --mock     # offline mock devices
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from concurrent.futures import ThreadPoolExecutor

from common import Timer, load_inventory


def _mock_nodes(n: int = 3):
    import mock_devices  # local import keeps --mock optional at runtime
    return [
        {"name": f"mock{i}", "host": "127.0.0.1", "loopback": f"{i}.{i}.{i}.{i}"}
        for i in range(1, n + 1)
    ]


def show_interfaces(node: dict, settings: dict, connect, fail_auth: bool = False) -> dict:
    """Work unit with per-task error handling (mechanism 1)."""
    try:
        conn = connect(node, settings, fail_auth=fail_auth)
        out = conn.send_command("show ip interface brief")
        conn.disconnect()
        return {"name": node["name"], "ok": True, "detail": "configured/verified"}
    except Exception as exc:
        return {"name": node["name"], "ok": False, "detail": f"{type(exc).__name__}: {exc}"}


def threads_batch(nodes, settings, connect, bad_index: int = 1) -> list[dict]:
    """Thread pool: one bad node must not stop the others."""
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=len(nodes)) as ex:
        futures = {}
        for i, node in enumerate(nodes):
            fail = i == bad_index
            futures[ex.submit(show_interfaces, node, settings, connect, fail)] = node["name"]
        for fut, name in futures.items():
            try:
                results.append(fut.result(timeout=settings.get("command_timeout", 30)))
            except Exception as exc:  # mechanism 2: result-timeout safety net
                results.append({"name": name, "ok": False, "detail": f"future error: {exc}"})
    return results


async def _one_with_deadline(node, settings, connect, bad_index: bool, timeout_s: float):
    try:
        async with asyncio.timeout(timeout_s):  # mechanism 4 (3.11+)
            return await asyncio.to_thread(
                show_interfaces, node, settings, connect, bad_index
            )
    except TimeoutError:
        return {"name": node["name"], "ok": False, "detail": f"timeout after {timeout_s}s"}
    except Exception as exc:
        return {"name": node["name"], "ok": False, "detail": f"{type(exc).__name__}: {exc}"}


async def asyncio_batch(nodes, settings, connect, bad_index: int = 1) -> list[dict]:
    """asyncio batch with return_exceptions + per-task timeout."""
    timeout_s = float(settings.get("command_timeout", 30))
    tasks = [
        _one_with_deadline(
            node, settings, connect,
            bad_index=(i == bad_index), timeout_s=timeout_s,
        )
        for i, node in enumerate(nodes)
    ]
    # mechanism 3: never raise for a single failed task
    return await asyncio.gather(*tasks, return_exceptions=True)


def report(title: str, results: list[dict], elapsed: float) -> int:
    print(f"\n{title} ({elapsed:.2f} s)")
    failures = 0
    for r in results:
        if isinstance(r, BaseException):
            r = {"name": "?", "ok": False, "detail": f"exception: {r}"}
        mark = "OK  " if r["ok"] else "FAIL"
        if not r["ok"]:
            failures += 1
        print(f"  [{mark}] {r['name']}: {r['detail']}")
    print(f"  => {len(results) - failures}/{len(results)} succeeded")
    return failures


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mock", action="store_true", help="offline mock devices")
    args = ap.parse_args()

    if args.mock:
        import mock_devices
        nodes = _mock_nodes(3)
        connect = mock_devices.simulate_connect
        settings: dict = {}
    else:
        inv = load_inventory()
        nodes, settings = inv["nodes"], inv.get("settings", {})
        from common import connect_ssh as connect

    print(f"Workshop batch: {len(nodes)} nodes, node index 1 gets bad credentials")

    with Timer() as t:
        thr = threads_batch(nodes, settings, connect)
    f1 = report("Thread pool batch", thr, t.elapsed)

    with Timer() as t:
        aio = asyncio.run(asyncio_batch(nodes, settings, connect))
    f2 = report("asyncio batch", aio, t.elapsed)

    # Exit code: non-zero only if EVERY node failed (batch totally broken).
    sys.exit(1 if (f1 == len(nodes) and f2 == len(nodes)) else 0)


if __name__ == "__main__":
    main()
