"""Service B: incoming HTTP operation and synthetic batch consumer."""
from opentelemetry import baggage, propagate, trace
from opentelemetry.context import Context
from opentelemetry.trace import Link, SpanKind

from common import Handler, serve, span_info, tracer_for

tracer = tracer_for("service-b")


def extract_context(headers):
    # KC-01 step 2: deliberately ignore all incoming propagation headers.
    return propagate.extract(headers, context=Context())


def handle_work(run_id, headers):
    parent_context = extract_context(headers)
    with tracer.start_as_current_span("b.work", context=parent_context,
                                      kind=SpanKind.SERVER,
                                      attributes={"lab.run_id": run_id}) as server_span:
        region = baggage.get_baggage("lab.region", context=parent_context)
        # KC-01 step 3: baggage is not automatically a span attribute.
        if region is not None:
            server_span.set_attribute("lab.region", region)
        with tracer.start_as_current_span("b.calculate", kind=SpanKind.INTERNAL,
                                          attributes={"lab.run_id": run_id}) as internal_span:
            internal = span_info(internal_span)
        return {"server": span_info(server_span), "internal": internal,
                "region": region, "received_headers": {key: headers[key] for key in
                    ("traceparent", "tracestate", "baggage", "x-request-id") if key in headers}}


def make_links(messages):
    # KC-01 step 4: build links to the message producer SpanContexts.
    links = []
    for message in messages:
        extracted = propagate.extract(message["carrier"], context=Context())
        producer_context = trace.get_current_span(extracted).get_span_context()
        if producer_context.is_valid:
            links.append(Link(producer_context, attributes={"lab.message": message["number"]}))
    return links


def consume_batch(run_id, messages):
    links = make_links(messages)
    # Independent batch trace. Do not use the first message as a parent.
    with tracer.start_as_current_span("b.consume", context=Context(),
                                      kind=SpanKind.CONSUMER, links=links,
                                      attributes={"lab.run_id": run_id}) as consumer_span:
        return {"span": span_info(consumer_span), "link_count": len(links)}


class ServiceB(Handler):
    def handle_lab(self):
        if self.path_only() == "/work":
            headers = self.incoming()
            self.send_json(handle_work(headers.get("x-lab-run-id", "manual"), headers))
        elif self.path_only() == "/batch" and self.command == "POST":
            body = self.read_json()
            self.send_json(consume_batch(body["run_id"], body["messages"]))
        else:
            self.send_json({"error": "unknown path"}, 404)


if __name__ == "__main__":
    serve(8765, ServiceB)
