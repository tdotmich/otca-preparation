"""Service A: ingress, outgoing HTTP request and synthetic message producers."""
from uuid import uuid4

from opentelemetry import baggage, context, propagate, trace
from opentelemetry.context import Context
from opentelemetry.trace import SpanKind

from common import Handler, MALFORMED, SERVICE_B, request_json, serve, span_info, tracer_for

tracer = tracer_for("service-a")


def inject_context(headers):
    # KC-01 step 2: this is deliberately NOT W3C context propagation.
    headers["x-request-id"] = span_info(trace.get_current_span())["trace_id"]


def call_service_b(run_id, fault):
    with tracer.start_as_current_span("a.call-b", kind=SpanKind.CLIENT,
                                      attributes={"lab.run_id": run_id}) as client_span:
        headers = {"x-lab-run-id": run_id}
        inject_context(headers)
        if fault == "drop":
            headers.pop("traceparent", None)
        elif fault == "malformed":
            headers["traceparent"] = MALFORMED
        downstream = request_json(SERVICE_B + "/work", headers=headers)
        return {"client": span_info(client_span), "sent_headers": headers, "downstream": downstream}


def handle_request(run_id, fault, incoming):
    # Ingress extraction is already correct; use it as an example.
    incoming_context = propagate.extract(incoming, context=Context())
    with tracer.start_as_current_span("a.request", context=incoming_context,
                                      kind=SpanKind.SERVER,
                                      attributes={"lab.run_id": run_id}) as server_span:
        # Explicitly attach a new Context carrying a harmless synthetic baggage entry.
        active_context = trace.set_span_in_context(server_span, incoming_context)
        token = context.attach(baggage.set_baggage("lab.region", "emea", context=active_context))
        try:
            result = call_service_b(run_id, fault)
        finally:
            context.detach(token)
        return {"run_id": run_id, "server": span_info(server_span), **result}


def produce_messages(run_id, include_invalid):
    messages = []
    for number in (1, 2):
        # Each message originates in a distinct trace. This is a simulated queue.
        with tracer.start_as_current_span("a.publish", context=Context(),
                                          kind=SpanKind.INTERNAL,
                                          attributes={"lab.run_id": run_id, "lab.message": number}) as producer_span:
            carrier = {}
            propagate.inject(carrier)
            messages.append({"number": number, "carrier": carrier, "producer": span_info(producer_span)})
    if include_invalid:
        messages.append({"number": 3, "carrier": {"traceparent": MALFORMED}})
    # HTTP is only a transport for the synthetic message envelope. No HTTP span here.
    consumer = request_json(SERVICE_B + "/batch", body={"run_id": run_id, "messages": messages})
    return {"run_id": run_id, "messages": messages, "consumer": consumer}


class ServiceA(Handler):
    def handle_lab(self):
        parameters = self.parameters()
        run_id = parameters.get("run", uuid4().hex)
        if self.path_only() == "/request":
            self.send_json(handle_request(run_id, parameters.get("fault", ""), self.incoming()))
        elif self.path_only() == "/batch":
            self.send_json(produce_messages(run_id, parameters.get("invalid") == "1"))
        else:
            self.send_json({"error": "unknown path"}, 404)


if __name__ == "__main__":
    serve(8764, ServiceA)
