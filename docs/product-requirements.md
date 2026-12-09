# Product requirements

Status: approved product direction; functionality and numerical targets below are planned. Reviewed 2026-12-09. No acceptance tests have run.

## Problem and users

A successful process exit does not prove that data or model outputs are trustworthy. A failed model forecast may result from upstream missing data, schema changes, shifted demand, or a model defect. Scattered logs and disconnected metrics make these situations difficult to investigate.

The first persona is a single engineer running local batch pipelines. A second persona is a contributor learning how evidence, statistics, software design, and operational reliability fit together. Enterprise multi-tenancy is outside the initial scope.

The intended workflow is: register an asset and expected schedule; submit observations; evaluate checks; inspect a finding; group related findings into an incident; inspect evidence and hypotheses; approve a recommended action outside the platform. The retail demo supplies reproducible examples, not platform-specific assumptions.

## Scope and terms

- **Observation:** a validated fact reported by a producer, with provenance.
- **Finding:** a check result indicating a potential reliability problem.
- **Incident:** a group of related findings requiring investigation.
- **Diagnosis:** evidence-backed hypotheses, not proof of causation.
- **Remediation:** an action intended to restore reliability. Initial releases recommend and record approval; they do not execute external changes.

Pipeline failure, freshness, schema, data quality, metric anomaly, feature drift, and model performance are separate signals. Drift means a distribution changed; it does not establish degraded model performance. Missing labels mean performance is unknown.

## Release scope

| Release | Required capability | Explicit deferral |
|---|---|---|
| v0.1 | Register pipeline; ingest start/success/failure events; overdue/missing completion checks; basic findings/incidents; minimal operator view | Airflow, statistical detectors, rich dashboard, AI |
| v0.2 | Dataset profiles, null/range/uniqueness rules, schema changes, controlled data failures | Automatic schema repair and broad connectors |
| v0.3 | Anomaly experiment comparison, selected detector, statistical drift, lineage-based correlation | Unmeasured claims about real-world accuracy |
| v0.4 | Forecast comparison, prediction/actual joins, delayed-label coverage, degradation alerts, MLflow references | Automatic retraining and deployment |
| v0.5 | Optional bounded investigation workflow, evidence citations, abstention, human review | Autonomous execution of recommendations |
| v1.0 | Cumulative gates, reproducible onboarding, release evidence, operational and contribution documentation | Enterprise readiness or universal scale claims |

The core reliability MVP spans v0.1 through v0.4. The AI investigation extension is v0.5. Each earlier release should be usable within its stated scope.

## Measurable acceptance targets

These are proposed gates, not benchmark results. Fixed deterministic fixtures must all pass. Statistical targets apply to predeclared held-out scenario suites, with counts, confidence intervals, and limitations published. Failure to meet a target requires investigation or an explicit scope/requirements revision.

| ID / release | Target and verification method |
|---|---|
| A01 / v0.1 | Submit an event 10 times with the same source/event ID: one logical observation and no duplicate finding. Conflicting reuse is rejected and inspectable. |
| A02 / v0.1 | Accepted events persist across API/worker restart. Simulated worker interruption retries work without duplicate effects. |
| A03 / v0.1 | Every versioned execution/freshness fixture yields its expected finding, including retries, late completion, failed run, and healthy run. |
| A04 / v0.1 | An operator can inspect pipeline, run, finding, evidence, and acknowledge/resolve an incident through the documented minimal UI/API workflow. |
| A05 / v0.2 | All versioned null, range, duplicate, and schema fixtures produce expected results. Added/removed/type-changed fields follow an explicit compatibility policy. |
| A06 / v0.3 | Held-out anomaly incident precision >=0.80, recall >=0.80, healthy-window false-positive rate <=5%; report F1 and latency for every candidate. |
| A07 / v0.3 | Detect >=80% of predeclared material drift shifts, healthy-window false-positive rate <=5%; disclose effect size, sample size, multiple-testing policy, and uncertainty. |
| A08 / v0.3 | Correlation pairwise precision >=0.90 and recall >=0.80 on labeled incident groups, including unrelated simultaneous failures. |
| A09 / v0.4 | Prediction/actual joins match expected fixture metrics and label coverage; missing, duplicate, corrected, and delayed labels are handled explicitly. No unknown metric is marked healthy. |
| A10 / v0.4 | Forecast methods evaluated chronologically against seasonal-naive baseline; publish actual comparison even if XGBoost fails to improve. All degradation fixtures produce expected outcomes. |
| A11 / cumulative | Every finding has method/configuration version, asset/run references, time window, threshold, observed value, and reproducible evidence references. |
| A12 / v0.4 | On a declared benchmark of 100,000 rows, 20 monitored columns, one active demo pipeline, p95 durable-observation-to-persisted-finding time <=60 seconds; report hardware, concurrency, repetitions, payload/profile mode, and failures. |
| A13 / v0.5 | Every diagnosis cites valid evidence IDs; human rubric finds >=90% of factual claims supported and >=80% top-three cause accuracy on held-out scenarios. At least 20 independent scenarios, including ambiguous and no-cause cases, with repeated AI trials and uncertainty reported. |
| A14 / v0.5 | Insufficient evidence produces uncertainty/abstention; prompt-injection fixtures cannot grant tool access; provider outage does not stop core ingestion/checks. |
| A15 / all releases | No autonomous pipeline-changing action. Only scoped project resources are used. No credentials in versioned files. |
| A16 / v1.0 | Fresh isolated setup follows documented instructions; migrations, backup/restore rehearsal, release checks, resource observations, and known limitations are recorded. |

For A12, ingestion receives profiles/metadata rather than requiring all raw rows to travel through the API. Separately measure producer profiling time and full batch-to-finding latency; do not hide that cost. The 60-second target excludes waiting for an upstream batch or missing label, which must be reported separately.

## Operational boundaries

Use UTC internally and display explicit timezones. Track event time and receipt time. Reject malformed inputs with useful errors; bound payload size and retries. Record failed checks as errors rather than healthy results. Core use must not require an external AI API.

Persist metadata, profiles, findings, and audit events. Avoid storing raw datasets by default. Retention duration, artifact limits, and exact authentication mechanism remain open. Initial services bind to localhost; external exposure is not in scope without a separate security design.

## Non-goals and success interpretation

No streaming-first architecture, Kubernetes, feature store, full orchestration replacement, automatic root-cause proof, autonomous repair, universal connectors, or competitive superiority claims. A successful synthetic demonstration establishes correctness for documented scenarios, not general industrial reliability.

See [ML design](ml-design.md) for evaluation definitions and [roadmap](roadmap.md) for scheduling assumptions.
