"""Offline fallback: local mock 'devices' for the Module 1 session.

When the GNS3 server/VPN is unreachable, run the demo, the error-handling
workshop, and the student skeletons against these in-process mock devices
instead of real CSR1000v nodes. Concurrency and error-handling logic are
still exercised; only the SSH transport is simulated.

Usage:
    python3 mock_devices.py            # run the built-in self-test

Integration:
    MockDevice.simulate_connect(node, settings) returns an object with
    send_config_set()/send_command()/disconnect() — the same surface the
    lab scripts use from netmiko, so student code paths stay identical
    except for the import.
"""

from __future__ import annotations

import time


class MockConnection:
    """Mimics the small netmiko surface used in Module 1."""

    def __init__(self, node: dict, fail_auth: bool = False, latency: float = 1.0):
        self.node = node
        self.fail_auth = fail_auth
        self.latency = latency
        self.running_config: dict[str, str] = {}
        self.connected = True
        # Simulate SSH handshake latency.
        time.sleep(latency)
        if fail_auth:
            raise ConnectionError(
                f"Mock SSH auth failure for {node['name']} (simulated)"
            )

    # -- netmiko-like surface ------------------------------------------------
    def send_config_set(self, commands) -> str:
        time.sleep(self.latency)  # per-command latency stand-in
        text = "\n".join(commands)
        self.running_config["applied"] = text
        return "OK (mock)"

    def send_command(self, command: str) -> str:
        time.sleep(self.latency / 2)
        if "interface brief" in command:
            lb = self.node.get("loopback", "0.0.0.0")
            return (
                "Interface                  IP-Address      Status\n"
                f"Loopback0                {lb}            up\n"
                "GigabitEthernet1          10.10.10.x      up\n"
            )
        if "running-config interface" in command:
            return self.running_config.get("applied", "")
        return "(mock output)"

    def disconnect(self) -> None:
        self.connected = False


def simulate_connect(node: dict, settings: dict, fail_auth: bool = False):
    """Drop-in replacement for common.connect_ssh in offline mode."""
    return MockConnection(node, fail_auth=fail_auth, latency=1.0)


def _self_test() -> None:
    nodes = [
        {"name": "mock1", "host": "127.0.0.1", "loopback": "1.1.1.1"},
        {"name": "mock2", "host": "127.0.0.1", "loopback": "2.2.2.2"},
    ]
    t0 = time.perf_counter()
    conns = [simulate_connect(n, {}) for n in nodes]
    for c in conns:
        c.send_config_set(["interface Loopback0", " ip address 1.1.1.1 255.255.255.255"])
        print(c.send_command("show ip interface brief"))
    elapsed = time.perf_counter() - t0
    print(f"Mock self-test OK in {elapsed:.2f} s (sequential)")

    # Auth-failure path used by the error-handling workshop.
    try:
        simulate_connect(nodes[0], {}, fail_auth=True)
    except ConnectionError as exc:
        print(f"Auth-failure simulation OK: {exc}")


if __name__ == "__main__":
    _self_test()
