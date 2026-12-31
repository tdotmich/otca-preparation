# 3. Distinguish tracestate, Baggage and attributes (5 min)

Service A adds `lab.region=emea` to Baggage. The upstream test also provides `tracestate: vendor=opaque`. B extracts both through the global propagator.

`.venv/bin/python inspect_lab.py upstream`{{exec}}

Find the three propagation headers in the HTTP response. Inspect `tracestate` and `attributes` on the exported spans.

The extracted `Context` contains Baggage. B reads it explicitly with `baggage.get_baggage(..., context=parent_context)`. Passing a Context as the parent of a new span does not necessarily activate all its non-span entries in Python. For subsequent downstream propagation, attach the extracted Context (or the appropriate derived Context) and detach it in a `finally` block.

Baggage is not automatically copied to telemetry attributes. Treat incoming baggage as untrusted data. Allowlist values when necessary and never propagate secrets. In this lab, the value is synthetic.

## Task

`nano service_b.py`{{exec}}

In `handle_work`, after the line that reads `lab.region`, explicitly copy the value to the **SERVER** span if it exists. Use the attribute name `lab.region`. Do not add the attribute to the INTERNAL span or the Resource.

`bash lab.sh restart`{{exec}}

`.venv/bin/python inspect_lab.py upstream`{{exec}}

Confirm that `tracestate` remains in the SpanContext of all four exported spans. Confirm that `lab.region` exists as a span attribute only on `b.work`.

Click **CHECK** or run `.venv/bin/python verify.py 3`{{exec}}.

<details><summary>Reference solution</summary>

Insert after `region = baggage.get_baggage(...)`:

```python
        if region is not None:
            server_span.set_attribute("lab.region", region)
```

Alternatively: `.venv/bin/python apply_solution.py 3 && bash lab.sh restart`{{exec}}.

</details>
