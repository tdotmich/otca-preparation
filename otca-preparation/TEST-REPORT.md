# KC-01 validation report

## Environment and scope

Creation environment: Linux, Python 3.13.5, installed OpenTelemetry API/SDK/OTLP HTTP exporter 1.42.1. Docker and a live Killercoda session were unavailable. Outbound package/image downloads were not available from this environment. The runtime tests used the lab's developer-only direct mode, which bypasses the Collector but sends real SDK-generated OTLP/HTTP Protobuf messages to the included capture service over loopback.

The scenario itself defaults to Collector mode; no learner step uses direct mode.

## Completed checks

| Check | Result |
| --- | --- |
| Python source parse, shell syntax (`bash -n`), JSON index syntax, YAML syntax | Passed |
| Every index asset, step, verification, intro and finish reference resolves | Passed |
| Collector pipeline refers to declared receiver and exporters (static) | Passed |
| Step 1: broken starter emits four spans in two traces | Passed |
| Step 2: original implementation rejected; fixed injection/extraction passes, including remote upstream parent | Passed |
| Step 3: missing explicit attribute rejected; fixed Baggage handling and tracestate preserved | Passed |
| Step 4: wrong span kinds/missing links rejected; fixed producer/consumer relationship passes | Passed |
| Step 5: invalid link rejected before repair; valid links, dropped/malformed traceparent and unsampled context verified after repair | Passed |
| Steps 2-4 rechecked after step 5 repairs | Passed |
| Step 6: known correct answers yield 10/10 and pass verification | Passed |

The first iteration exposed an issue with the Python context supplied to Baggage lookup. The implementation now explicitly reads the extracted context. The repaired implementation passed the runtime tests.

The combined `tests/smoke.sh --direct` execution reached the execution environment's time limit after step 3. The remaining checks above were performed successfully in a separate runtime test. The smoke script includes extra reset and failing-quiz checks that were not exercised as part of the completed combined run. An end-to-end smoke run is still required; see below.

## Outstanding verification

- Run `bash tests/smoke.sh` on an isolated Ubuntu environment with working Docker and Internet access. This tests dependency installation, image pull, the actual Collector configuration and Collector-to-capture delivery, each step's checks, quiz pass/fail and reset. No full Collector run is claimed here.
- Import the repository in Killercoda, start a fresh Ubuntu scenario, confirm the asset upload and every CHECK button, and confirm Markdown rendering and executable command links. Verify the time required for the initial download in your environment.
- Re-run the scenario after changing dependency versions or the Collector image.

The underlying implementation is ready for this acceptance test; published deployment and actual Killercoda runtime validation remain outstanding.
