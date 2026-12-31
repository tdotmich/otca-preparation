"""Local teaching backend: decode real OTLP/HTTP Protobuf trace exports.

Not a production storage backend. The buffer is intentionally bounded.
"""
import gzip
import threading
from collections import deque

from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest, ExportTraceServiceResponse,
)
from opentelemetry.proto.trace.v1.trace_pb2 import Span
from common import Handler, serve

spans = deque(maxlen=4000)
lock = threading.Lock()


def attributes_map(attributes):
    result = {}
    for attribute in attributes:
        value = attribute.value
        field = value.WhichOneof("value")
        if field in ("string_value", "bool_value", "int_value", "double_value"):
            result[attribute.key] = getattr(value, field)
    return result


def decode_spans(payload):
    request = ExportTraceServiceRequest.FromString(payload)
    for resource_spans in request.resource_spans:
        resource = attributes_map(resource_spans.resource.attributes)
        for scope_spans in resource_spans.scope_spans:
            for span in scope_spans.spans:
                yield {
                    "service": resource.get("service.name", "unknown"),
                    "scope": scope_spans.scope.name,
                    "name": span.name,
                    "kind": Span.SpanKind.Name(span.kind).removeprefix("SPAN_KIND_"),
                    "trace_id": span.trace_id.hex(),
                    "span_id": span.span_id.hex(),
                    "parent_span_id": span.parent_span_id.hex(),
                    "tracestate": span.trace_state,
                    "attributes": attributes_map(span.attributes),
                    "links": [{"trace_id": link.trace_id.hex(), "span_id": link.span_id.hex(),
                               "attributes": attributes_map(link.attributes)} for link in span.links],
                }


class Capture(Handler):
    def handle_lab(self):
        if self.path_only() == "/v1/traces" and self.command == "POST":
            data = self.rfile.read(int(self.headers["Content-Length"]))
            if self.headers.get("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
            received = list(decode_spans(data))
            with lock:
                spans.extend(received)
            response = ExportTraceServiceResponse().SerializeToString()
            self.send_response(200)
            self.send_header("Content-Type", "application/x-protobuf")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)
        elif self.path_only() == "/traces" and self.command == "GET":
            run_id = self.parameters().get("run")
            with lock:
                result = [span for span in spans if not run_id or span["attributes"].get("lab.run_id") == run_id]
            self.send_json(result)
        else:
            self.send_json({"error": "unknown path"}, 404)


if __name__ == "__main__":
    serve(8766, Capture)
