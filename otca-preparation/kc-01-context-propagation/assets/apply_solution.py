"""Apply the exact reference edits for one step; safe to run twice."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EDITS = {
    2: [
        ("service_a.py", 'headers["x-request-id"] = span_info(trace.get_current_span())["trace_id"]', 'propagate.inject(headers)'),
        ("service_b.py", 'return Context()\n', 'return propagate.extract(headers, context=Context())\n'),
    ],
    3: [
        ("service_b.py", '# Add an explicit allowlisted attribute here.', 'if region is not None:\n            server_span.set_attribute("lab.region", region)'),
    ],
    4: [
        ("service_a.py", 'kind=SpanKind.INTERNAL,\n', 'kind=SpanKind.PRODUCER,\n'),
        ("service_b.py", 'kind=SpanKind.SERVER, links=links,', 'kind=SpanKind.CONSUMER, links=links,'),
        ("service_b.py", '    return []\n', '''    links = []
    for message in messages:
        extracted = propagate.extract(message["carrier"], context=Context())
        producer_context = trace.get_current_span(extracted).get_span_context()
        links.append(Link(producer_context, attributes={"lab.message": message["number"]}))
    return links
'''),
    ],
    5: [
        ("service_b.py", '        links.append(Link(producer_context, attributes={"lab.message": message["number"]}))', '        if producer_context.is_valid:\n            links.append(Link(producer_context, attributes={"lab.message": message["number"]}))'),
    ],
}


def apply(step):
    for filename, before, after in EDITS[step]:
        file = ROOT / filename
        content = file.read_text()
        if content.count(before) == 1:
            file.write_text(content.replace(before, after, 1))
            print(f"Updated {filename}")
        elif after in content:
            print(f"Already applied: {filename}")
        else:
            raise SystemExit(f"Cannot find exact starter text in {filename}. Apply the reference solution manually.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=int, choices=EDITS)
    arguments = parser.parse_args()
    apply(arguments.step)
    print("Restart the applications: bash lab.sh restart")
