"""Shared helpers for the Module 1 concurrency lab.

Synthetic credentials only. Credentials are read from environment
variables — never hard-code them and never commit real values.

Environment variables:
    LAB_SSH_USER  — synthetic SSH username for the lab devices
    LAB_SSH_PASS  — synthetic SSH password for the lab devices
"""

from __future__ import annotations

import os
import time
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - friendly error for students
    raise SystemExit("PyYAML is missing. Run:  pip install -r requirements.txt")


def load_inventory(path: str | Path = "inventory.yaml") -> dict:
    """Load the node inventory. Copy inventory.example.yaml first."""
    p = Path(path)
    if not p.exists():
        raise SystemExit(
            f"Inventory file {p} not found. "
            "Copy inventory.example.yaml to inventory.yaml and edit it."
        )
    with p.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not data or "nodes" not in data:
        raise SystemExit(f"Inventory {p} has no 'nodes' section.")
    return data


def get_credentials() -> tuple[str, str]:
    """Return (user, password) from environment variables.

    The defaults are deliberately obviously-synthetic placeholders so a
    forgotten export fails loudly instead of silently using real secrets.
    """
    user = os.environ.get("LAB_SSH_USER", "lab-synthetic-user")
    password = os.environ.get("LAB_SSH_PASS", "lab-synthetic-password")
    if user == "lab-synthetic-user" or password == "lab-synthetic-password":
        print(
            "WARNING: LAB_SSH_USER/LAB_SSH_PASS not set; using synthetic "
            "placeholders. Export the real lab values before connecting."
        )
    return user, password


def connect_ssh(node: dict, settings: dict, fail_auth: bool = False):
    """Open a netmiko connection to one node (lab-only settings).

    hostkey_verify=False is acceptable ONLY inside the isolated lab;
    it skips the paramiko host-key prompt (see the module brief's
    "Common failures" section).

    fail_auth is a workshop hook used by error_handling_example.py: it raises
    a simulated auth failure so the partial-failure path can be demonstrated
    without touching real credentials.
    """
    if fail_auth:
        raise ConnectionError(
            f"Simulated SSH auth failure for {node.get('name', node.get('host'))} "
            "(lab workshop only)"
        )

    from netmiko import ConnectHandler

    user, password = get_credentials()
    return ConnectHandler(
        device_type="cisco_ios",
        host=node["host"],
        username=user,
        password=password,
        port=int(settings.get("ssh_port", 22)),
        timeout=int(settings.get("connect_timeout", 10)),
        session_timeout=int(settings.get("command_timeout", 30)),
        # Lab-only: isolated GNS3 lab, synthetic credentials.
        hostkey_verify=False,
    )


class Timer:
    """Tiny wall-clock timing harness used by all lab scripts."""

    def __enter__(self) -> "Timer":
        self._start = time.perf_counter()
        return self

    def __exit__(self, *exc) -> None:
        self.elapsed = time.perf_counter() - self._start


def loopback_config(loopback_ip: str) -> str:
    """Idempotent config snippet: create Loopback0 with a /32 address."""
    return (
        "interface Loopback0\n"
        " description module1-concurrency-lab\n"
        f" ip address {loopback_ip} 255.255.255.255\n"
    )
