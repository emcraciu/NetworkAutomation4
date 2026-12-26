# Module 1 placement check (owner-administered, first 20 minutes)

Purpose: decide per the approved brief whether the full concurrency session
runs or the module is **waived** for this cohort. Waiver is valid **only**
through this assessment, never by student self-report. The check also
confirms every student has a working Python 3.11+ environment before the lab.

Format is a proposal pending owner sign-off (open risk in the brief).

## Part A — Concept questions (10 minutes, written, no laptops)

1. What is the difference between I/O-bound and CPU-bound work? Give one
   example of each from network automation.
2. Why does the GIL make threads a reasonable choice for SSH automation but
   a poor choice for heavy data processing?
3. What does `asyncio.gather(*tasks)` do that a plain `for` loop with
   `await` cannot?
4. You are fanning out `show ip interface brief` to 5 routers with netmiko.
   Which approach fits — asyncio coroutines or a thread pool — and why?
5. What must your code do so that one unreachable device does not abort the
   whole batch? Name at least two mechanisms.

## Part B — Coding task (10 minutes, laptops)

Write a program that, given a list of fake "device names", prints each name
after a 2-second simulated wait (use `time.sleep(2)` or `asyncio.sleep(2)`),
and finishes in well under 10 seconds for 5 devices — i.e. demonstrate that
the waits overlap.

Acceptance: output shows all 5 names and total wall-clock time <= ~4 s
(any concurrency mechanism counts: threads, asyncio, or similar).

## Part C — Environment check (during check-in)

- `python3 --version` is 3.11 or newer.
- Student can create and activate a venv and run `pip install -r requirements.txt`.

## Scoring and waiver rule (owner decision)

| Result | Decision |
|---|---|
| Part A: >= 3/5 correct AND Part B completes under the time bound AND env OK | Waive Module 1; release the 3 hours per the outline variants |
| Any part failed | Run the full session for the whole cohort (no partial waivers) |

Record: date, cohort, per-student result summary, owner signature/initials.
Attach the record to the course repo (no student secrets inside).

## Notes

- If waived, Modules 2-11 still reference concurrency concepts; the instructor
  should keep `instructor_demo.py` as an optional 10-minute teaser at the
  start of Module 2.
- The check deliberately avoids network access so it works even if the GNS3
  server or VPN is down.
