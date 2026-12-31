# 1. Diagnose the disconnected trace (5 min)

An HTTP request crosses two services. Both services export spans to the same Collector. However, they appear in different traces.

## Inspect the baseline

`.venv/bin/python inspect_lab.py normal`{{exec}}

The output contains the HTTP response and the exported spans. The response shows the headers that A sent and B received. The exported data comes from the Collector, not from the HTTP response.

For a compact view, run:

```bash
.venv/bin/python inspect_lab.py normal | .venv/bin/python -c 'import json,sys; data=json.load(sys.stdin); print(data["http_result"]["sent_headers"]); [print(s["service"], s["name"], s["kind"], s["trace_id"], s["span_id"], s["parent_span_id"] or "ROOT") for s in data["exported_spans"]]'
```{{exec}}

Also inspect the Collector debug output:

`docker logs --tail 100 otca-kc01-collector`{{exec}}

Find the injection and extraction functions in the two services:

`grep -A4 '^def inject_context' service_a.py; grep -A4 '^def extract_context' service_b.py`{{exec}}

## Tasks

1. Identify the four spans and their two trace IDs.
2. Identify the parent-child relationship inside each service.
3. Explain why `x-request-id` is not sufficient to establish a W3C trace relationship.
4. Identify the two functions that need changes. Do not change them yet.

The Collector cannot reconstruct the missing causal relationship just because both services export to it. Propagation occurs in-band with the application request. Export occurs out-of-band over OTLP.

Click **CHECK** before you repair the code. This step deliberately expects broken behaviour. If you have already fixed it, move to step 2.

Terminal equivalent: `.venv/bin/python verify.py 1`{{exec}}
