"""00 — Sequential baseline (student skeleton).

Goal: measure how long it takes to configure Loopback0 on every node ONE
DEVICE AT A TIME. This is the baseline your parallel scripts must beat.

TODO(1): implement configure_node() — connect over SSH, push the loopback
         config idempotently, read it back with 'show ip interface brief'.
TODO(2): run main() against your inventory and record the wall-clock time
         in your run log.

Safety: synthetic credentials via environment variables only
(LAB_SSH_USER / LAB_SSH_PASS). Isolated lab only.
"""

from common import Timer, connect_ssh, load_inventory, loopback_config


def configure_node(node: dict, settings: dict) -> dict:
    """Configure Loopback0 on one node and verify it. Returns a result dict.

    TODO(1):
      1. conn = connect_ssh(node, settings)
      2. out = conn.send_config_set(loopback_config(node["loopback"]).splitlines())
      3. verify = conn.send_command("show ip interface brief")
         -> check that Loopback0 with the expected IP appears
      4. conn.send_command("write memory")   # keep config across reloads
      5. conn.disconnect()
      6. return {"name": node["name"], "ok": True/False, "detail": ...}
    """
    raise NotImplementedError("TODO(1): implement sequential configuration")


def main() -> None:
    inv = load_inventory()
    settings = inv.get("settings", {})
    results = []

    with Timer() as t:
        for node in inv["nodes"]:
            # Sequential on purpose: one device at a time.
            results.append(configure_node(node, settings))

    print(f"\nSequential run: {t.elapsed:.2f} s for {len(results)} nodes")
    for r in results:
        print(f"  {r['name']}: {'OK' if r['ok'] else 'FAIL'} {r.get('detail', '')}")


if __name__ == "__main__":
    main()
