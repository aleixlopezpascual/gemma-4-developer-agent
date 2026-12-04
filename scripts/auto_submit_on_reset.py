#!/usr/bin/env python3
"""Check Kaggle quota and submit one explicitly selected notebook version."""

from __future__ import annotations

import argparse
import re
import subprocess
import time


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--competition", default="gemma-4-developer-agent")
    parser.add_argument("--kernel", required=True, help="Notebook identifier in owner/slug format.")
    parser.add_argument("--version", required=True, type=int)
    parser.add_argument("--message", default="Reviewed Gemma 4 agent submission")
    parser.add_argument("--wait-seconds", type=int, default=0, help="Maximum time to poll for quota.")
    parser.add_argument("--submit", action="store_true", help="Authorize one submission attempt.")
    args = parser.parse_args()

    slug = r"[A-Za-z0-9][A-Za-z0-9_-]*"
    if not re.fullmatch(slug, args.competition) or not re.fullmatch(f"{slug}/{slug}", args.kernel):
        parser.error("Provide a competition slug and a notebook identifier in owner/slug format.")
    if args.version < 1 or args.wait_seconds < 0:
        parser.error("Version must be positive and wait time must be nonnegative.")
    if not args.submit:
        print(f"Dry run for {args.kernel} version {args.version} in {args.competition}.")
        return 0

    kaggle = ["kaggle", "competitions"]
    deadline = time.monotonic() + args.wait_seconds
    while True:
        try:
            limits = subprocess.run(
                [*kaggle, "submission-limits", args.competition],
                capture_output=True, text=True, timeout=30, check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            print("Could not query Kaggle submission limits.")
            return 1
        quota = re.search(r"^Remaining today: ([0-9]+)(.*)$", limits.stdout, re.MULTILINE)
        if limits.returncode or quota is None:
            print("Could not verify Kaggle submission limits.")
            return 1
        if int(quota[1]) > 0:
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0 or "lifetime cap" in quota[2]:
            print("No Kaggle submission slot is available.")
            return 1
        time.sleep(min(remaining, 60))

    try:
        submission = subprocess.run(
            [
                *kaggle, "submit", args.competition,
                "--kernel", args.kernel, "--version", str(args.version),
                "--file", "submission.zip", f"--message={args.message}",
            ],
            capture_output=True, text=True, timeout=120, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        print("Submission could not be confirmed. Check the Kaggle submissions page.")
        return 1
    if submission.returncode:
        print("Submission could not be confirmed. Check the Kaggle submissions page.")
        return 1
    print("Kaggle accepted the submission.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
