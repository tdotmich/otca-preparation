# KC-01 | Context propagation and span relationships

**Level:** Intermediate / OTCA revision. **Duration:** 40-50 minutes of practical work, plus initial download time. Finish within one Killercoda session if possible. The free environment has a one-hour limit; it does not preserve your changes when it expires.

This lab targets three incorrect answers in Diagnostic 01: Q24 (`traceparent`), Q26 (span links), and Q45 (`SpanKind`). You already know API/SDK separation, resource attributes and basic sampling. This scenario builds on those concepts.

## Architecture

```text
HTTP request       in-band context         HTTP request
   ----> Service A ----------------------> Service B
         SERVER -> CLIENT                   SERVER -> INTERNAL
             |                                    |
             +---------- OTLP/HTTP ----------------+
                              |
                    Collector :4318
                      /           \
                 debug logs     OTLP/HTTP
                                     |
                             capture :8766
```

Service A runs on port 8764 and Service B on 8765. A Python capture service decodes actual OTLP Protobuf messages received from the Collector. It exposes a small JSON API for inspection and verification. No external backend is necessary.

The application uses **manual** instrumentation. This lets you see exactly where context is injected and extracted. In production, prefer supported instrumentation libraries. The custom `lab.*` attributes are teaching attributes, not official semantic conventions. All data is synthetic. Do not use production data or credentials.

## Start the lab

Run the following command once. It installs the pinned Python SDK into a virtual environment, starts the Collector in Docker, and starts the Python services. Allow time for the first image and package downloads.

`cd /opt/otca-kc01 && bash setup.sh`{{exec}}

Wait for `KC-01 ready (collector mode).` If setup fails, read the terminal output and retry the same command after fixing the cause. You can inspect status with `bash lab.sh status`.

All subsequent commands assume the working directory is `/opt/otca-kc01`. Run `cd /opt/otca-kc01` again if necessary.

To preserve the diagnostic value, attempt the tasks before you read the solutions. Each step has a CHECK button and a terminal equivalent. The checks create fresh requests and validate the telemetry exported by the Collector.
