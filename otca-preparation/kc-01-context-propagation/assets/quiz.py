"""Ten original OTCA-style practice questions. No official exam content."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUESTIONS = [
    ("Which W3C HTTP header carries the trace ID and sending span ID?",
     ["baggage", "traceparent", "tracestate", "x-request-id"], "B",
     "traceparent contains version, trace ID, parent ID and trace flags. tracestate carries vendor-specific state; baggage carries contextual entries."),
    ("A's CLIENT span calls B. Which identifier does B normally use as its SERVER span's parent span ID?",
     ["A's CLIENT span ID", "A's trace ID", "A's SERVER span ID", "B's new span ID"], "A",
     "The injected active CLIENT SpanContext establishes the remote parent. B creates a fresh span ID and keeps the trace ID."),
    ("A batch consumer processes messages originating in three independent traces. What represents all three causal relationships without multiple parents?",
     ["Three parent IDs", "Three baggage entries", "A common resource", "Three span links"], "D",
     "A span has at most one parent but can have multiple links, including links to other traces. Links do not merge trace IDs."),
    ("Which pair of span kinds normally describes a synchronous HTTP call?",
     ["PRODUCER and CONSUMER", "INTERNAL and INTERNAL", "CLIENT and SERVER", "SERVER and CLIENT, in that order"], "C",
     "CLIENT describes the outgoing request; SERVER describes the receiving operation. PRODUCER and CONSUMER describe deferred operations."),
    ("A service extracts a baggage entry. What happens to that entry in exported spans by default?",
     ["It becomes a resource attribute", "It becomes a span event", "It becomes a metric dimension", "It is not automatically a span attribute"], "D",
     "Baggage is propagated context, not telemetry attributes. Instrumentation can explicitly copy selected entries."),
    ("A valid remote traceparent has sampled bit 0. The SDK uses ParentBased with AlwaysOn for roots and default remote-parent delegates. What happens?",
     ["The SDK drops the child span but can propagate the trace context", "The SDK always exports because the root sampler is AlwaysOn", "The SDK must create a new trace", "The Collector changes the sampled bit to 1"], "A",
     "The valid remote parent controls the ParentBased decision. Its default unsampled delegate drops the child span; a non-recording SpanContext still propagates."),
    ("What is the purpose of tracestate?",
     ["To store the full span payload", "To carry arbitrary application secrets", "To convey vendor-specific trace context", "To list all parent span IDs"], "C",
     "tracestate carries vendor-specific tracing information alongside traceparent. It is not a general-purpose baggage store."),
    ("An incoming traceparent has an all-zero trace ID. What should a W3C-compliant propagator do?",
     ["Replace the zero digits with random digits and retain the parent", "Treat the header as invalid", "Accept it if sampled bit is 1", "Convert it to baggage"], "B",
     "An all-zero trace ID (or span ID) is invalid. Without another valid parent, a new root span can start a new trace."),
    ("Why supply known span links when creating a span rather than waiting until it ends?",
     ["They turn into parent IDs", "They force the Collector to keep the trace", "They prevent all propagation failures", "A head sampler can consider links available at creation"], "D",
     "Creation-time links are available for sampling decisions. A link added later cannot change an already-made head-sampling decision."),
    ("Two services export spans to the same Collector, but their trace IDs differ for the same request. Which action addresses the cause?",
     ["Configure context injection and extraction across the service boundary", "Increase the Collector batch size", "Set both service.name values equal", "Use the same span name for both operations"], "A",
     "The application must propagate trace context in-band. The Collector receives telemetry out-of-band; sharing a Collector does not create parent-child relationships."),
]


def grade(answers):
    if len(answers) != len(QUESTIONS):
        return 0
    return sum(answer == question[2] for answer, question in zip(answers, QUESTIONS))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--answers", help="For non-interactive use, ten letters A-D in question order")
    arguments = parser.parse_args()
    if arguments.answers:
        answers = list(arguments.answers.replace(" ", "").upper())
        if len(answers) != len(QUESTIONS) or any(answer not in "ABCD" for answer in answers):
            parser.error("Supply exactly ten A-D letters.")
    else:
        answers = []
        for number, (question, options, _, _) in enumerate(QUESTIONS, 1):
            print(f"\n{number}. {question}")
            for letter, option in zip("ABCD", options):
                print(f"   {letter}. {option}")
            while True:
                answer = input("Answer: ").strip().upper()
                if len(answer) == 1 and answer in "ABCD":
                    answers.append(answer)
                    break
                print("Enter A, B, C or D.")
    score = grade(answers)
    path = ROOT / ".state/quiz-result.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"answers": answers, "score": score}, indent=2) + "\n")
    print(f"\nScore: {score}/{len(QUESTIONS)} (target: 8/10)\n")
    for number, (answer, (_, _, correct, explanation)) in enumerate(zip(answers, QUESTIONS), 1):
        print(f"{number}. {'Correct' if answer == correct else 'Incorrect'} | your answer {answer} | correct {correct}\n   {explanation}")


if __name__ == "__main__":
    main()
