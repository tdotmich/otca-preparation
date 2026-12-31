"""Small lab framework. The applications use manual OTel instrumentation."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.parse import parse_qs, urlsplit

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.sampling import ALWAYS_ON, ParentBased

SERVICE_A = "http://127.0.0.1:8764"
SERVICE_B = "http://127.0.0.1:8765"
CAPTURE = "http://127.0.0.1:8766"
MALFORMED = "00-00000000000000000000000000000000-1111111111111111-01"


def tracer_for(service_name):
    provider = TracerProvider(
        resource=Resource.create({"service.name": service_name}),
        sampler=ParentBased(root=ALWAYS_ON),
    )
    provider.add_span_processor(SimpleSpanProcessor(OTLPSpanExporter(
        endpoint=os.environ.get("KC01_OTLP_ENDPOINT", "http://127.0.0.1:4318/v1/traces"),
        timeout=5,
    )))
    trace.set_tracer_provider(provider)
    return trace.get_tracer("otca.kc01", "1.0.0")


def span_info(span):
    span_context = span.get_span_context()
    return {
        "trace_id": format(span_context.trace_id, "032x"),
        "span_id": format(span_context.span_id, "016x"),
        "sampled": span_context.trace_flags.sampled,
        "recording": span.is_recording(),
        "tracestate": span_context.trace_state.to_header(),
    }


def request_json(url, headers=None, body=None):
    request_headers = dict(headers or {})
    data = None
    if body is not None:
        request_headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    with urlopen(Request(url, headers=request_headers, data=data), timeout=20) as response:
        return json.load(response)


class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        payload = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def incoming(self):
        # HTTP header names are case-insensitive; normalise to lowercase.
        return {name.lower(): value for name, value in self.headers.items()}

    def parameters(self):
        return {name: values[0] for name, values in parse_qs(urlsplit(self.path).query).items()}

    def path_only(self):
        return urlsplit(self.path).path

    def read_json(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))

    def do_GET(self):
        self.dispatch()

    def do_POST(self):
        self.dispatch()

    def dispatch(self):
        try:
            if self.path_only() == "/health":
                self.send_json({"status": "ok"})
            else:
                self.handle_lab()
        except Exception as error:
            import traceback
            traceback.print_exc()
            self.send_json({"error": str(error)}, 500)


def serve(port, handler):
    ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()
