# 2. Repair W3C Trace Context (8 min)

## Theory

A `traceparent` header (version 00) has four fields:

```text
00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
 |               |                       |          |
version       trace ID                 parent ID   flags
1 byte        16 bytes                 8 bytes     1 byte
```

The parent ID is the span ID of the sending span. The receiving operation has a new span ID. It shares the trace ID of the sending span. The least significant bit in trace flags indicates whether the trace is sampled. Other bits may also exist; do not compare the complete byte to `01` to test sampling.

`tracestate` can convey vendor-specific tracing state. `baggage` carries application-defined contextual data. Neither replaces `traceparent`.

## Tasks

Edit both files. Use `nano` or another terminal editor.

`nano service_a.py`{{exec}}

In `inject_context`, replace the custom request-ID implementation with the OpenTelemetry Propagators API. Inject into the existing `headers` dictionary while the CLIENT span is active. Do not hardcode header values.

`nano service_b.py`{{exec}}

In `extract_context`, extract the incoming propagation headers into a fresh `Context`. Pass the returned context to the existing `start_as_current_span` call. Do not use the trace ID as a parent span ID.

Restart both applications after saving:

`bash lab.sh restart`{{exec}}

Inspect a new request with no upstream parent and a request that includes a valid remote parent:

`.venv/bin/python inspect_lab.py normal`{{exec}}

`.venv/bin/python inspect_lab.py upstream`{{exec}}

Expected graph for the second request:

```text
external parent (not exported by this lab)
  A: a.request    SERVER
    A: a.call-b   CLIENT
      B: b.work   SERVER
        B: b.calculate INTERNAL
```

All four spans must share the supplied upstream trace ID. B's SERVER span must have A's CLIENT span ID as its parent ID.

Click **CHECK** or run `.venv/bin/python verify.py 2`{{exec}}.

<details><summary>Hint</summary>

The `propagate` module has `inject(carrier)` and `extract(carrier, context=...)` functions. The headers dictionary is the carrier. The SDK uses W3C Trace Context and W3C Baggage in this lab.

</details>

<details><summary>Reference solution (reveal only after attempting)</summary>

In `service_a.py`, replace the body of `inject_context` with:

```python
    propagate.inject(headers)
```

In `service_b.py`, replace the body of `extract_context` with:

```python
    return propagate.extract(headers, context=Context())
```

Alternatively, apply the exact starter edits: `.venv/bin/python apply_solution.py 2 && bash lab.sh restart`{{exec}}.

</details>
