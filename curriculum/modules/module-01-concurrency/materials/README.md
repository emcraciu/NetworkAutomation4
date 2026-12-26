# Module 1 — Concurrency for network automation: materials

Implementation materials for the approved Module 1 brief
(`../module-brief.md`). All examples use **synthetic credentials only** and
are safe for an isolated, authorized GNS3 lab. No file in this folder may
contain real credentials or secrets.

## Contents

| File | Audience | Purpose |
|---|---|---|
| `placement-check.md` | Instructor/owner | The 20-minute placement check that decides whether the full session runs or the module is waived |
| `requirements.txt` | Students | Pinned Python dependencies (Python 3.11+) |
| `inventory.example.yaml` | Students | Example node inventory (copy to `inventory.yaml`, fill in real lab values; never commit real credentials) |
| `00_sequential_baseline.py` | Students | Skeleton: sequential SSH baseline with the timing harness |
| `01_parallel_threads.py` | Students | Skeleton: thread-pool parallel configuration (student TODOs) |
| `02_parallel_asyncio.py` | Students | Skeleton: asyncio parallel configuration (student TODOs) |
| `instructor_demo.py` | Instructor | Concurrent SSH + concurrent pings vs sequential, with timing output |
| `error_handling_example.py` | Instructor | Worked example: partial-failure report (one bad node, others succeed) |
| `mock_devices.py` | Instructor | Offline fallback: local mock SSH-style device simulator when the GNS3 server is unreachable |

## Lab prerequisites (verify before the session)

1. Remote GNS3 server (3.0.x) reachable over WireGuard; per-user accounts active.
2. Lab project with 2-3x CSR1000v IOS XE 17.3.8a nodes, started, SSH enabled
   via console bootstrap with synthetic credentials (Module 4 pattern, or
   instructor pre-provisions).
3. Each student has Python 3.11+ with `pip` and can create a venv.
4. Students copy `inventory.example.yaml` to `inventory.yaml` and fill in the
   lab values; credentials come from environment variables, never from the
   file.

## Suggested session flow (matches the brief's 180-minute plan)

1. **0-20** Placement check (`placement-check.md`); record waiver decision.
2. **20-45** Concepts: event loop, `async`/`await`, `gather` vs threads.
3. **45-55** Break.
4. **55-85** Instructor demo (`instructor_demo.py`) — run against the lab
   project, or against `mock_devices.py` offline.
5. **85-140** Guided lab: students complete the TODOs in
   `00_sequential_baseline.py`, `01_parallel_threads.py`,
   `02_parallel_asyncio.py` and compare timings.
6. **140-155** Error-handling workshop (`error_handling_example.py`): break
   one node's credentials, observe the partial-failure report.
7. **155-170** Independent practice: students change node set/timeouts.
8. **170-180** Wrap-up and exit check.

## Safety rules

- Synthetic credentials only; `hostkey_verify=False` is acceptable **only**
  inside the isolated lab.
- No secrets in any committed file; students' `inventory.yaml` and logs with
  real host details must stay out of git (see `projects/` conventions).
- Scripts must be idempotent so a dropped WireGuard session can be recovered
  by simply re-running.
