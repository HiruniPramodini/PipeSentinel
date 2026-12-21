# Engineering references and competitive context

Status: limited desk research, reviewed 2026-12-09. This is not a hands-on product benchmark, exhaustive feature matrix, or procurement recommendation. Vendor documentation is evidence of documented capabilities, not independently measured performance. PipeSentinel has minimal health/configuration infrastructure but no implemented reliability capabilities to benchmark against these products.

## Reference concepts

| Reference | Source-backed concept | Planned lesson for PipeSentinel | Boundary |
|---|---|---|---|
| Monte Carlo | Table monitoring documents freshness, volume, and schema-change signals. [Official table monitor documentation](https://docs.getmontecarlo.com/docs/pipeline-observability) | Represent data reliability using multiple observable signals and preserve context. | Do not reproduce proprietary thresholding or claim comparable coverage. |
| Arize AI | Its monitoring material connects model performance, drift, and investigation. [Official ML monitoring page](https://arize.com/products/ml-monitoring/) | Separate distribution change from measured performance and help users investigate relationships. | No parity, accuracy, scale, pricing, or deployment comparison has been tested. |
| Evidently | The official repository describes distribution checks and reports with pass/fail conditions. [Official repository](https://github.com/evidentlyai/evidently) | Explicit references, methods, and thresholds make checks inspectable. | It is a possible future comparison tool, not an installed dependency or verified integration. |
| MLflow | Tracking records experiment parameters, code versions, metrics, and output artifacts. [Official tracking documentation](https://mlflow.org/docs/latest/ml/tracking/) | Link model evidence to reproducible experiments in the external demonstration. | Experiment tracking does not by itself implement PipeSentinel's incident workflow. |
| OpenTelemetry | Defines telemetry signals such as traces, metrics, and logs. [Official signals documentation](https://opentelemetry.io/docs/concepts/signals/) | Use stable identity and correlation context; eventually instrument the platform itself. | No collector, exporter, or protocol support is implemented. |
| OpenLineage | A public lineage specification is the intended research reference. [Specification entry point](https://openlineage.io/docs/spec/) | Investigate mapping job/run/dataset identity to declared lineage. | This entry point could not be retrieved during this review. Detailed field mappings and compatibility remain unverified. |

No proprietary implementation details are assumed. Public documentation may change; implementation should consult the documentation for the exact selected version and record the retrieval date.

## Positioning hypothesis

PipeSentinel aims to become organizational reliability software connecting existing pipelines, monitoring evidence and managing investigation/recovery workflows. Initial delivery is local and narrow; final direction includes identity, tenant isolation, integrations, self-hosting and potential hosted SaaS. A reproducible failure laboratory supports evaluation; teaching guides development. These are hypotheses, not evidence of lower cost, greater speed, accuracy or ease of operation than alternatives.

The demonstration should show what was built, the workload tested, and where it fails. Comparisons should use equivalent inputs, documented configuration, licensed datasets, and reproducible methods before any quantitative claim is made.

## Build versus integrate

Implement narrow ingestion contracts, basic checks, correlation, and incident evidence to learn the fundamentals. Use established libraries for validated tabular operations, statistics, and experiment tracking instead of rebuilding numerical foundations. Later compare an in-house detector with a suitable library implementation if that answers a concrete research question.

Alternatives include adopting a monitoring framework directly, integrating multiple existing tools, or building only a thin incident layer. Adoption reduces maintenance but may offer less practice in core design. A custom platform teaches integration and evaluation but creates an ongoing correctness and maintenance burden. Keep initial scope small enough to explain and test.

## Research still required

- Verify OpenLineage semantics before designing a compatible adapter.
- Examine exact library APIs and licenses for selected versions in Phase 01B and later release work.
- Define any future comparative experiment before collecting results.
- Review data handling, authentication, retention, and resource requirements for integrations.
- Do not infer product absences from omissions in these sources.
