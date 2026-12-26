"""01 — Parallel configuration with a thread pool (student skeleton).

Goal: same task as 00_sequential_baseline.py, but all nodes are configured
concurrently with concurrent.futures.ThreadPoolExecutor. Threads fit here
because netmiko/paramiko SSH calls are blocking I/O.

TODO(1): reuse configure_node() (import from 00 or copy it).
TODO(2): submit one task per node to a ThreadPoolExecutor.
TODO(3): collect results with executor.map or as_completed and print a
         per-device report plus the wall-clock time.
TODO(4): compare with the sequential baseline in your run log.

Remember: ONE connection per task — never share a single netmiko
connection between threads.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed

from common import Timer, load_inventory


def main() -> None:
    inv = load_inventory()
    settings = inv.get("settings", {})

    # TODO(2): with ThreadPoolExecutor(max_workers=len(inv["nodes"])) as ex:
    #              futures = {ex.submit(configure_node, n, settings): n for n in inv["nodes"]}
    #          ... collect results, print report ...
    raise NotImplementedError("TODO(2): implement the thread-pool fan-out")


if __name__ == "__main__":
    main()
