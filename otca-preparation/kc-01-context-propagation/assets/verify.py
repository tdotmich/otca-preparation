"""Black-box checks against actual OTLP spans, not code text."""
import argparse
import json
import re
import sys
from pathlib import Path
from inspect_lab import run_case, UPSTREAM_TRACE, UPSTREAM_SPAN

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def sync_spans(exported):
    require(len(exported) == 4, f"Expected four exported spans; got {len(exported)}. Check application and Collector logs.")
    by_name = {span["name"]: span for span in exported}
    require(set(by_name) == {"a.request", "a.call-b", "b.work", "b.calculate"}, "Missing or duplicate spans.")
    request, client, work, internal = (by_name[name] for name in ("a.request", "a.call-b", "b.work", "b.calculate"))
    require([span["kind"] for span in (request, client, work, internal)] == ["SERVER", "CLIENT", "SERVER", "INTERNAL"], "Incorrect HTTP span kinds.")
    require([span["service"] for span in (request, client, work, internal)] == ["service-a", "service-a", "service-b", "service-b"], "Incorrect resource service.name.")
    require(client["parent_span_id"] == request["span_id"] and client["trace_id"] == request["trace_id"], "A's CLIENT span must be a child of A's SERVER span.")
    require(internal["parent_span_id"] == work["span_id"] and internal["trace_id"] == work["trace_id"], "B's INTERNAL span must be a child of B's SERVER span.")
    require(len({span["span_id"] for span in exported}) == 4, "Every operation must have a distinct span ID.")
    return request, client, work, internal


def connected(result, exported):
    request, client, work, internal = sync_spans(exported)
    require(len({span["trace_id"] for span in exported}) == 1, "Still more than one trace. Inspect injection in A and extraction in B.")
    require(work["parent_span_id"] == client["span_id"], "B's parent must be the outgoing CLIENT span in A, not A's SERVER span.")
    header = result["sent_headers"].get("traceparent", "")
    require(re.fullmatch(r"00-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}", header), "Missing or invalid W3C traceparent header.")
    version, trace_id, parent_id, flags = header.split("-")
    require(trace_id == client["trace_id"] and parent_id == client["span_id"] and int(flags, 16) & 1, "traceparent must carry A's CLIENT SpanContext with sampled bit set.")
    require(result["downstream"]["received_headers"].get("traceparent") == header, "B did not receive the injected header.")
    return request, client, work, internal


def check1():
    result, exported = run_case("normal")
    request, client, work, internal = sync_spans(exported)
    require(request["trace_id"] != work["trace_id"] and not work["parent_span_id"], "Step 1 expects the starter fault: two disconnected traces. If you fixed it already, continue to step 2.")
    require("x-request-id" in result["sent_headers"] and "traceparent" not in result["sent_headers"], "Expected the original broken sender.")
    print("PASS: four spans arrived, but two traces exist. The sender used a request ID instead of W3C context.")


def check2():
    result, exported = run_case("normal")
    request, *_ = connected(result, exported)
    require(not request["parent_span_id"], "A should start a root span when no upstream context exists.")
    result, exported = run_case("upstream")
    request, *_ = connected(result, exported)
    require(request["trace_id"] == UPSTREAM_TRACE and request["parent_span_id"] == UPSTREAM_SPAN,
            "A must continue the supplied upstream trace.")
    print("PASS: both root and remote-parent requests produce a connected four-span chain.")


def check3():
    result, exported = run_case("upstream")
    request, client, work, internal = connected(result, exported)
    require(result["sent_headers"].get("tracestate") == "vendor=opaque", "The vendor tracestate entry must propagate.")
    require(all(span["tracestate"] == "vendor=opaque" for span in exported), "The exported SpanContexts must preserve tracestate.")
    require(result["downstream"]["region"] == "emea", "B must read the propagated Baggage value.")
    require("lab.region=emea" in result["downstream"]["received_headers"].get("baggage", ""), "Missing W3C baggage header.")
    require(work["attributes"].get("lab.region") == "emea", "Explicitly copy the allowlisted baggage entry into B's SERVER span.")
    require(all("lab.region" not in span["attributes"] for span in (request, client, internal)), "Baggage must not appear automatically on other spans.")
    print("PASS: tracestate and baggage propagate; only the selected span has the explicit attribute.")


def batch_checks(case):
    result, exported = run_case(case)
    require(len(exported) == 3, f"Expected three spans (two producers and one consumer); got {len(exported)}.")
    producers = [span for span in exported if span["name"] == "a.publish"]
    consumers = [span for span in exported if span["name"] == "b.consume"]
    require(len(producers) == 2 and len(consumers) == 1, "Incorrect producer/consumer spans.")
    consumer = consumers[0]
    require(all(span["kind"] == "PRODUCER" and span["service"] == "service-a" for span in producers), "Use PRODUCER for the two message publication spans.")
    require(consumer["kind"] == "CONSUMER" and consumer["service"] == "service-b", "Use CONSUMER for the batch processing span.")
    require(len({span["trace_id"] for span in exported}) == 3 and all(not span["parent_span_id"] for span in exported), "The two producer traces and batch consumer trace must remain separate roots.")
    require(len(consumer["links"]) == 2 and result["consumer"]["link_count"] == 2, "The batch consumer must have exactly two valid links.")
    expected = {(span["trace_id"], span["span_id"]) for span in producers}
    actual = {(link["trace_id"], link["span_id"]) for link in consumer["links"]}
    require(expected == actual, "Each link must refer to the original producer SpanContext, not the consumer or a new trace.")
    print(f"PASS: {case} has three distinct traces and exactly two valid producer links.")


def check4():
    batch_checks("batch")


def check5():
    batch_checks("invalid-batch")
    for case in ("drop", "malformed"):
        result, exported = run_case(case)
        request, client, work, internal = sync_spans(exported)
        require(request["trace_id"] != work["trace_id"] and not work["parent_span_id"], f"{case}: B must create a new root when W3C parent is absent or invalid.")
    result, exported = run_case("unsampled")
    info = [result["server"], result["client"], result["downstream"]["server"], result["downstream"]["internal"]]
    require(all(item["trace_id"] == UPSTREAM_TRACE for item in info), "Unsampled context must still propagate.")
    require(all(not item["recording"] and not item["sampled"] for item in info), "This ParentBased sampler must drop spans under an unsampled parent.")
    require(len(exported) == 0, "No spans should export for this unsampled request.")
    print("PASS: missing/malformed traceparent splits the trace; valid unsampled context still propagates without exports.")


def check6():
    from quiz import QUESTIONS, grade
    result_file = ROOT / ".state/quiz-result.json"
    require(result_file.exists(), "Run the knowledge check first: python quiz.py")
    answers = json.loads(result_file.read_text())["answers"]
    score = grade(answers)
    require(score >= 8, f"Score {score}/{len(QUESTIONS)}. Review the explanations, then retry. Target: 8/10.")
    print(f"PASS: knowledge check {score}/{len(QUESTIONS)}.")


CHECKS = {1: check1, 2: check2, 3: check3, 4: check4, 5: check5, 6: check6}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=int, choices=CHECKS)
    arguments = parser.parse_args()
    try:
        CHECKS[arguments.step]()
    except Exception as error:
        print(f"NOT PASSED: {error}", file=sys.stderr)
        print(f"If services are unavailable, check bash {ROOT}/lab.sh status and .state/*.log.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
