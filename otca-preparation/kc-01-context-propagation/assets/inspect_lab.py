"""Generate a fresh test run and display the exported telemetry."""
import argparse
import json
import time
from uuid import uuid4
from urllib.parse import urlencode
from common import SERVICE_A, CAPTURE, request_json

UPSTREAM_TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"
UPSTREAM_SPAN = "00f067aa0ba902b7"


def run_case(case, expected_count=None):
    run_id = uuid4().hex
    parameters = {"run": run_id}
    headers = {}
    path = "/request"
    if case in ("upstream", "unsampled"):
        headers = {"traceparent": f"00-{UPSTREAM_TRACE}-{UPSTREAM_SPAN}-{'00' if case == 'unsampled' else '01'}",
                   "tracestate": "vendor=opaque"}
    elif case in ("drop", "malformed"):
        parameters["fault"] = case
    elif case in ("batch", "invalid-batch"):
        path = "/batch"
        if case == "invalid-batch":
            parameters["invalid"] = "1"
    result = request_json(SERVICE_A + path + "?" + urlencode(parameters), headers=headers)
    if expected_count is None:
        expected_count = 0 if case == "unsampled" else 3 if path == "/batch" else 4
    deadline = time.monotonic() + (1.0 if expected_count == 0 else 5.0)
    while True:
        exported = request_json(CAPTURE + "/traces?" + urlencode({"run": run_id}))
        if (expected_count and len(exported) >= expected_count) or time.monotonic() >= deadline:
            break
        time.sleep(0.1)
    return result, exported


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["normal", "upstream", "drop", "malformed", "unsampled", "batch", "invalid-batch"])
    arguments = parser.parse_args()
    result, exported = run_case(arguments.case)
    print(json.dumps({"http_result": result, "exported_spans": exported}, indent=2))


if __name__ == "__main__":
    main()
