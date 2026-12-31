# 4. Connect independent traces with span links (9 min)

## Scenario

Two messages originate in separate traces. A batch worker processes both messages. It needs to record both causal relationships without assigning multiple parents.

```text
Trace A: message publication 1 ----- link -----+
                                               |
Trace B: message publication 2 ----- link -----+--> Trace C: batch processing
```

The lab simulates message delivery using a JSON envelope over HTTP. There is no real message broker. The HTTP transport does not have its own spans for this example. The model represents deferred message production and consumption.

A span has at most one parent and can have multiple links. A link does not merge traces. If links are available at span creation, supply them then; a head sampler can examine them.

| SpanKind | Meaning |
| --- | --- |
| CLIENT | Outgoing synchronous request |
| SERVER | Incoming synchronous request |
| PRODUCER | Initiates a deferred operation |
| CONSUMER | Processes a deferred operation |
| INTERNAL | Operation internal to a service |

`.venv/bin/python inspect_lab.py batch`{{exec}}

## Tasks

`nano service_a.py`{{exec}}

In `produce_messages`, correct the `SpanKind` on `a.publish` to describe message publication. Leave the two root contexts and carrier injection unchanged.

`nano service_b.py`{{exec}}

In `make_links`, iterate over the messages. Extract each message's `carrier` with `propagate.extract`. Obtain its `SpanContext` via `trace.get_current_span(extracted).get_span_context()`. Create a `Link` with that context and a `lab.message` attribute set to the message number. Return the list of links.

In `consume_batch`, correct the `SpanKind` on `b.consume`. Keep `context=Context()` (a new root) and pass the links when you create the span.

Restart and inspect the export:

`bash lab.sh restart`{{exec}}

`.venv/bin/python inspect_lab.py batch`{{exec}}

Expected result: two PRODUCER spans, one CONSUMER span, three trace IDs, no parent IDs, two links on the consumer. The links refer to the actual producer trace and span IDs. The consumer does not share either producer's trace ID.

Click **CHECK** or run `.venv/bin/python verify.py 4`{{exec}}.

<details><summary>Reference solution</summary>

Set `kind=SpanKind.PRODUCER` in `produce_messages` and `kind=SpanKind.CONSUMER` in `consume_batch`.

Replace `make_links` with:

```python
def make_links(messages):
    links = []
    for message in messages:
        extracted = propagate.extract(message["carrier"], context=Context())
        producer_context = trace.get_current_span(extracted).get_span_context()
        links.append(Link(producer_context, attributes={"lab.message": message["number"]}))
    return links
```

This first implementation deliberately assumes every message has a valid context. Step 5 adds validation.

Alternatively: `.venv/bin/python apply_solution.py 4 && bash lab.sh restart`{{exec}}.

</details>
