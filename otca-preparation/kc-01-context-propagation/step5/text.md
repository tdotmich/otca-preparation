# 5. Troubleshoot invalid and unsampled context (7 min)

## Experiment A: missing and invalid traceparent

`.venv/bin/python inspect_lab.py drop`{{exec}}

`.venv/bin/python inspect_lab.py malformed`{{exec}}

The first case removes `traceparent` after injection. The second replaces it with an all-zero trace ID. W3C Trace Context requires valid, non-zero trace and parent IDs. In both cases B creates a root span in a new trace. `tracestate` alone cannot supply a valid remote parent.

## Experiment B: valid unsampled context

`.venv/bin/python inspect_lab.py unsampled`{{exec}}

This request includes a valid trace ID and sampled bit 0. Both SDKs use a ParentBased sampler with AlwaysOn for roots and default delegates for remote/local sampled and unsampled parents. The applications continue to propagate the trace ID, but the spans are non-recording and no spans export. This is expected for this sampler, not a general rule for every sampler.

Compare the HTTP response (`recording`, `sampled`, `trace_id`) with `exported_spans`. The SDK's ability to propagate valid context does not depend on exporting a recorded span.

## Experiment C: invalid message context

`.venv/bin/python inspect_lab.py invalid-batch`{{exec}}

The third message contains an invalid trace ID. This lab requires the consumer to link only to valid producer contexts. The Python SDK may retain an invalid link if it has attributes; do not rely on it to remove the link for you.

`nano service_b.py`{{exec}}

Modify `make_links` to create a link only if `producer_context.is_valid` is true. Preserve the valid links and the two different trace IDs. Do not generate a replacement producer span for the invalid message.

`bash lab.sh restart`{{exec}}

`.venv/bin/python inspect_lab.py invalid-batch`{{exec}}

Click **CHECK** or run `.venv/bin/python verify.py 5`{{exec}}. The check verifies the invalid-message filter, missing and malformed W3C headers, and the ParentBased sampling behaviour.

<details><summary>Reference solution</summary>

Guard the existing append operation with:

```python
        if producer_context.is_valid:
            links.append(Link(producer_context, attributes={"lab.message": message["number"]}))
```

Alternatively: `.venv/bin/python apply_solution.py 5 && bash lab.sh restart`{{exec}}.

</details>
