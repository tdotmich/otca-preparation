# OTCA preparation | KC-01

A GitHub-ready Killercoda scenario for intermediate OpenTelemetry revision. This repository contains one complete scenario. Future scenarios can live alongside it. KC-01 addresses Diagnostic 01 questions 24, 26 and 45 (W3C Trace Context, span links and SpanKind). It also tests related Baggage and sampling concepts.

**Expected study time:** 40-50 minutes plus setup downloads. A free Killercoda session has a one-hour limit. Save notes outside the environment if necessary. The lab uses original practice questions and is not an official Linux Foundation course.

## Publish to Killercoda

1. Extract this ZIP. Create an empty GitHub repository (for example `otca-preparation`). Private repositories are supported via a deploy key; confirm your account options in Killercoda.
2. Upload the **contents** of `otca-preparation/` to the root of the repository. Do not add another parent folder. Preserve the `kc-01-context-propagation/` directory, including `index.json`, `assets/`, and all step files. Use Git or GitHub's upload interface.
3. Sign in at [Killercoda](https://killercoda.com/). Open the creator area and add the repository name (owner/repository) and branch (usually `main`).
4. In the Killercoda creator repository settings, copy the deploy key into the GitHub repository's Settings > Deploy keys. Read-only access is sufficient.
5. In the GitHub repository's Settings > Webhooks, create the webhook from the Killercoda creator repository settings. Use the supplied payload URL and secret. Set the content type to `application/json`.
6. Open Creator Scenarios. Select **OTCA KC-01 | Context propagation and span relationships**. Run the setup command shown in the introduction. Click CHECK after each step.

The documented setup is at https://killercoda.com/creators/get-started. Each push to the connected branch updates the scenario. There is no need to use the structure.json grouping feature for a single scenario.

Example Git CLI workflow from the extracted `otca-preparation` directory (replace the URL with your repository URL):

```bash
git init -b main
git add .
git commit -m "Add OTCA KC-01 scenario"
git remote add origin https://github.com/YOUR-ACCOUNT/otca-preparation.git
git push -u origin main
```

## Scenario contents

| Step | Exercise | Verification |
| --- | --- | --- |
| 1 | Diagnose broken propagation | Four spans, two traces, missing W3C header |
| 2 | Repair injection and extraction | Shared trace ID, exact parent IDs, remote upstream context |
| 3 | Tracestate and Baggage | Header propagation and explicit attribute on one span |
| 4 | Span links and kinds | Two producers, one consumer, two actual links, three trace IDs |
| 5 | Invalid context and sampling | Invalid link excluded; missing/malformed header; unsampled context |
| 6 | Ten-question quiz | At least 8/10; answer explanations |

The scenario provides inline hints and reference solutions, optional exact-edit solution scripts, a final solved source reference, Python services, pinned direct dependencies, a Collector config, startup and reset scripts, telemetry inspection tooling, and six automatic checks. The quiz is original practice material.

## Local Linux alternative

Use an isolated Linux VM with Python 3.10+, Python venv support, Docker, curl, and Internet access to PyPI and the container registry. The scenario is designed for Killercoda Ubuntu 24.04 with Docker. Docker uses Linux host networking. The fixed ports must be free: 4318, 8764, 8765 and 8766. The setup runs in the working directory and does not use production credentials.

Copy the assets to a disposable working directory (do not modify the starter repository):

```bash
mkdir -p "$HOME/otca-kc01-work"
cp kc-01-context-propagation/assets/* "$HOME/otca-kc01-work/"
cd "$HOME/otca-kc01-work"
bash setup.sh
.venv/bin/python inspect_lab.py normal
.venv/bin/python verify.py 1
```

Use the step Markdown files in order as the lab guide. Replace `/opt/otca-kc01` with your local working directory where necessary. The `verify.py` commands work without Killercoda. Shell scripts in `step*/verify.sh` are specifically for the Killercoda asset destination.

To restart applications after editing code: `bash lab.sh restart`. To inspect logs: `docker logs otca-kc01-collector` or `tail -n 50 .state/service_a.log .state/service_b.log .state/capture.log`. To stop the lab: `bash lab.sh stop`. To restart the complete lab: `bash lab.sh start`. To restore the original starter applications while the lab is running: `bash lab.sh reset`. The starter backup is created on first setup. Stop the lab and use a fresh copy of assets if you need a clean environment.

## Test the repository

Run `bash tests/smoke.sh` on a disposable Linux environment with Docker. It copies the assets into a temporary directory, installs dependencies, starts the Collector, tests the expected broken behaviour, applies each solution in order, tests each repaired behaviour, runs quiz pass/fail checks, and cleans up. It uses the same ports as the lab; stop any active lab first.

`bash tests/smoke.sh --direct` is an optional developer-only test. It requires a Python environment with the pinned requirements already installed (set `KC01_PYTHON` to the executable if necessary). It bypasses the Collector and tests actual SDK OTLP/HTTP exports into the capture service. It is not equivalent to an end-to-end Collector or Killercoda test.

See [TEST-REPORT.md](TEST-REPORT.md) for the checks completed during creation and the outstanding checks. Live Killercoda rendering and deployment are not claimed to have been tested.

## Design decisions and limitations

- Uses real OpenTelemetry Python SDK 1.42.1 and Collector core 0.128.0. These are pinned, known releases, not the latest releases. The direct dependencies are pinned; transitive dependencies and the Docker image digest are not fully locked.
- Uses a lightweight, in-memory teaching backend instead of Jaeger or Prometheus. It decodes the actual OTLP/HTTP Protobuf trace payload and offers a JSON inspection endpoint. The Collector debug exporter also logs traces. The capture buffer holds at most 4,000 spans, not a production store.
- A synthetic message envelope models producer/consumer semantics. It is not a real broker or queue. No Kubernetes infrastructure is needed.
- Explicit sampling (`ParentBased(root=ALWAYS_ON)`) makes the exercises repeatable. A simple span processor and synchronous Collector exporter configuration make exports easy to verify. These are teaching choices, not production performance recommendations.
- All listeners bind to loopback. The Collector uses host networking on the isolated Linux environment. Do not use sensitive data; Killercoda environments are ephemeral. No credentials or secrets are bundled.
- Tests check observed runtime behaviour, not the exact text of the learner's implementation. The first check expects the starter fault and will fail after repair by design.
- This is a tracing lab. Collector connectors, tail sampling, metric exemplars, persistent queues and the remaining OTCA domains belong to subsequent scenarios.

## References

- [Killercoda creator documentation](https://killercoda.com/creators) and [scenario examples](https://github.com/killercoda/scenario-examples)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/) and [W3C Baggage](https://www.w3.org/TR/baggage/)
- [OpenTelemetry Trace API](https://opentelemetry.io/docs/specs/otel/trace/api/), [Trace SDK](https://opentelemetry.io/docs/specs/otel/trace/sdk/), [Python propagation](https://opentelemetry.io/docs/languages/python/propagation/)
- [Collector configuration](https://opentelemetry.io/docs/collector/configuration/), [Collector Docker installation](https://opentelemetry.io/docs/collector/install/docker/)
- [Python SDK 1.42.1](https://pypi.org/project/opentelemetry-sdk/1.42.1/), [Collector v0.128.0](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.128.0)
