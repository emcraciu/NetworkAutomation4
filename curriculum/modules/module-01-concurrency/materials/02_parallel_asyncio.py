"""02 — Parallel configuration with asyncio (student skeleton).

Goal: same task again, this time with asyncio. netmiko is blocking, so the
idiomatic pattern is: run the blocking SSH work in a thread via
asyncio.to_thread(), and fan out with asyncio.gather().

TODO(1): write async def configure_all(nodes, settings) using
         asyncio.gather(*(asyncio.to_thread(configure_node, n, settings) ...)).
TODO(2): wrap it in asyncio.run() inside main() with the Timer harness.
TODO(3): discuss in your notes: which of 01/02 is easier to extend with
         per-task timeouts, and why?

Safety: one connection per coroutine; asyncio.run once per program.
"""

import asyncio

from common import Timer, load_inventory


async def configure_all(nodes: list[dict], settings: dict) -> list[dict]:
    # TODO(1): fan out configure_node over all nodes with asyncio.gather.
    raise NotImplementedError("TODO(1): implement the asyncio fan-out")


def main() -> None:
    inv = load_inventory()
    settings = inv.get("settings", {})

    with Timer() as t:
        results = asyncio.run(configure_all(inv["nodes"], settings))

    print(f"\nAsyncio run: {t.elapsed:.2f} s for {len(results)} nodes")
    for r in results:
        print(f"  {r['name']}: {'OK' if r['ok'] else 'FAIL'} {r.get('detail', '')}")


if __name__ == "__main__":
    main()
