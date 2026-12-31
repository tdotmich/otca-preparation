# KC-01 complete

You have examined actual OTLP trace exports and repaired the relationship between spans across two services. You also examined links across independent traces, five span kinds, Baggage, malformed context and sampling flags.

## Retain these distinctions

- A trace ID identifies the trace. A span ID identifies one span. The outgoing CLIENT span ID is normally the remote SERVER span's parent ID.
- `traceparent` establishes the trace relationship. `tracestate` carries vendor-specific trace information. `baggage` carries contextual key-value data.
- Links represent causal relationships without additional parents and without merging trace IDs.
- An unsampled, valid SpanContext can still propagate; the particular SDK sampling policy determines recording and export.
- Collector pipelines receive exported telemetry. They do not inject context into application requests.

Revisit the [W3C Trace Context specification](https://www.w3.org/TR/trace-context/), [OpenTelemetry Trace API](https://opentelemetry.io/docs/specs/otel/trace/api/), [Trace SDK sampling](https://opentelemetry.io/docs/specs/otel/trace/sdk/#sampling), and [Python propagation](https://opentelemetry.io/docs/languages/python/propagation/) as needed.

Optional cleanup: `bash lab.sh stop`{{exec}}. This stops only the lab processes and lab Collector container. It does not remove unrelated containers or images.

To repeat the practical exercises in the same environment, use `bash lab.sh reset` (restores the starter Python applications and removes the quiz result). Run `bash lab.sh start` instead of `restart` if the lab has already been stopped, then reset.

**Next recommended scenario:** KC-02, Collector connectors.
