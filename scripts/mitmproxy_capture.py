#!/usr/bin/env python3
"""Summarize matching HTTP flows in a saved mitmproxy capture, read-only."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import tempfile


def running():
    """Entry point when mitmdump loads this file as an addon."""
    from mitmproxy import ctx, flowfilter, http, io
    from mitmproxy.exceptions import FlowReadException

    try:
        path, expression = json.loads(os.environ["MITMPROXY_CAPTURE_JOB"])
        try:
            predicate = flowfilter.parse(expression)
        except ValueError:
            print(json.dumps({"error": "Invalid mitmproxy filter expression."}))
            return

        counts = Counter()
        flows = []
        with Path(path).open("rb") as capture:
            for flow in io.FlowReader(capture).stream():
                if not isinstance(flow, http.HTTPFlow) or not predicate(flow):
                    continue
                status = flow.response.status_code if flow.response is not None else None
                counts[str(status) if status is not None else "no_response"] += 1
                # shortcut: return only the first 100 IDs; add paging if users need full ID inventories.
                if len(flows) < 100:
                    flows.append({"id": flow.id, "status": status})
        print(json.dumps({"count": sum(counts.values()), "by_status": counts, "flows": flows}))
    except (OSError, FlowReadException):
        print(json.dumps({"error": "Could not read the capture as a mitmproxy flow file."}))
    finally:
        ctx.master.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("filter", help="A mitmproxy filter expression; use ~all to count all HTTP flows")
    args = parser.parse_args()
    capture = args.capture.expanduser().resolve()
    if not capture.is_file():
        parser.error("Capture must be an existing regular file.")
    if not args.filter.strip():
        parser.error("A mitmproxy filter expression is required.")

    env = os.environ.copy()
    env.pop("MITMPROXY_CASE_SENSITIVE_FILTERS", None)
    env["MITMPROXY_CAPTURE_JOB"] = json.dumps([str(capture), args.filter])
    addon = Path(__file__).resolve()
    try:
        with tempfile.TemporaryDirectory(prefix="mitmproxy-capture-") as directory:
            result = subprocess.run(
                ["mitmdump", "-nq", "--set", f"confdir={directory}", "-s", str(addon)],
                env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60, check=True,
            )
        report = json.loads(result.stdout)
    except FileNotFoundError:
        parser.exit(1, "mitmdump is not installed or is not in PATH.\n")
    except subprocess.TimeoutExpired:
        parser.exit(1, "Capture analysis exceeded 60 seconds.\n")
    except (OSError, subprocess.CalledProcessError, ValueError):
        parser.exit(1, "mitmdump could not complete capture analysis.\n")
    if "error" in report:
        parser.exit(1, f"{report['error']}\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
