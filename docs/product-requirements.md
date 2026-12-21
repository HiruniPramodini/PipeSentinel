# Product requirements

Status: approved product direction; functionality and numerical targets below are planned. Reviewed 2026-12-09. No acceptance tests have run.

## Problem and users

A successful process exit does not prove that data or model outputs are trustworthy. A failed model forecast may result from upstream missing data, schema changes, shifted demand, or a model defect. Scattered logs and disconnected metrics make these situations difficult to investigate.

The initial deployment serves one local operator and one bootstrap workspace. The final product serves organization administrators, pipeline/data engineers, ML engineers and incident responders through self-hosted deployment, with hosted SaaS as a potential deployment model. It is intended to be functional organizational software; teaching is the development method, not a substitute for operational requirements. Tenant-aware architecture begins in v0.1. Complete memberships, OIDC and RBAC are scheduled for v0.7; shared deployment is prohibited until their gates pass.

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
| v0.1 | Tenant-aware pipeline registration, scoped producer keys, start/success/failure/retry events, duration/freshness checks, durable work, basic findings/incidents, minimal operator workflow | Full memberships, public/shared deployment, Airflow, statistical detectors, rich dashboard, AI |
| v0.2 | Dataset profiles, null/range/uniqueness rules, schema changes, controlled data failures | Automatic schema repair and broad connectors |
| v0.3 | Six-method anomaly comparison, selected detector, statistical data/feature drift | Full lineage correlation; unmeasured accuracy claims |
| v0.4 | Model registration/versioning, forecast comparison, prediction drift, prediction/actual joins, delayed-label coverage, degradation alerts, MLflow references | Automatic retraining and deployment |
| v0.5 | Declared lineage, downstream impact, incident correlation, bounded AI investigation, evidence citations, abstention, human review | Autonomous execution of recommendations |
| v0.6 | Complete operator frontend and investigation workflows; responsive/accessibility verification | Full organization administration |
| v0.7 | Organization/team management, OIDC, RBAC, tenant isolation and authorization tests | Hosted service readiness without operational gates |
| v0.8 | Scoped integrations, email/Slack/webhooks, configurable notifications, historical reports | Universal connector coverage |
| v0.9 | Retention enforcement, audit review, security/load/recovery checks, reproducible deployments and runbooks | Unsupported production-readiness claims |
| v1.0 | Fully functional public release within documented deployment/workload limits; all cumulative gates and licensing review | Universal scale/enterprise readiness claims |
| v2.0 | Proposed streaming, justified scaling and policy-approved automated remediation | Unbounded autonomy or bypassing approval policy |

The core reliability MVP spans v0.1 through v0.4. The AI investigation extension is v0.5. Each earlier release should be usable within its stated scope.

## Measurable acceptance targets

These are proposed gates, not benchmark results. Fixed deterministic fixtures must all pass. Statistical targets apply to predeclared held-out scenario suites, with counts, confidence intervals, and limitations published. Failure to meet a target requires investigation or an explicit scope/requirements revision.

| ID / release | Target and verification method |
|---|---|
| A01 / v0.1 | Submit an event 10 times with the same tenant/source/event ID: one logical observation and no duplicate finding. Conflicting reuse is rejected and inspectable; separate tenants cannot collide. |
| A02 / v0.1 | Accepted events persist across API/worker restart. Simulated worker interruption retries work without duplicate effects. |
| A03 / v0.1 | Every versioned execution/freshness fixture yields its expected finding, including retries, late completion, failed run, and healthy run. |
| A04 / v0.1 | An operator can inspect pipeline, run, finding, evidence, and acknowledge/resolve an incident through the documented minimal UI/API workflow. |
| A05 / v0.2 | All versioned null, range, duplicate, and schema fixtures produce expected results. Added/removed/type-changed fields follow an explicit compatibility policy. |
| A06 / v0.3 | Held-out anomaly incident precision >=0.80, recall >=0.80, healthy-window false-positive rate <=5%; report F1 and latency for every candidate. |
| A07 / v0.3 | Detect >=80% of predeclared material drift shifts, healthy-window false-positive rate <=5%; disclose effect size, sample size, multiple-testing policy, and uncertainty. |
| A08 / v0.5 | Correlation pairwise precision >=0.90 and recall >=0.80 on labeled incident groups, including unrelated simultaneous failures; lineage impact matches known graph fixtures. |
| A09 / v0.4 | Prediction/actual joins match expected fixture metrics and label coverage; missing, duplicate, corrected, and delayed labels are handled explicitly. No unknown metric is marked healthy. |
| A10 / v0.4 | Forecast methods evaluated chronologically against seasonal-naive baseline; publish actual comparison even if XGBoost fails to improve. All degradation fixtures produce expected outcomes. |
| A11 / cumulative | Every finding has method/configuration version, asset/run references, time window, threshold, observed value, and reproducible evidence references. |
| A12 / v0.4 | On a declared benchmark of 100,000 rows, 20 monitored columns, one active demo pipeline, p95 durable-observation-to-persisted-finding time <=60 seconds; report hardware, concurrency, repetitions, payload/profile mode, and failures. |
| A13 / v0.5 | Every diagnosis cites valid evidence IDs; human rubric finds >=90% of factual claims supported and >=80% top-three cause accuracy on held-out scenarios. At least 20 independent scenarios, including ambiguous and no-cause cases, with repeated AI trials and uncertainty reported. |
| A14 / v0.5 | Insufficient evidence produces uncertainty/abstention; prompt-injection fixtures cannot grant tool access; provider outage does not stop core ingestion/checks. |
| A15 / v0.1-v1.0 | No autonomous pipeline-changing action. Only scoped project resources are used. No credentials in versioned files. v2.0 automation requires a separate policy/approval design, not an exemption from current controls. |
| A16 / v1.0 | Fresh isolated setup follows documented instructions; migrations, backup/restore rehearsal, release checks, resource observations, and known limitations are recorded. |
| A17 / v0.1 | All negative credential/scope/tenant fixtures deny access without exposing another workspace's metadata. Missing context fails closed in services and worker jobs. This is not a multi-tenant certification. |
| A18 / v0.1 | Late/conflicting terminal events, retries and duration fixtures follow the contract state policy. Stale lease completion cannot overwrite newer work; retry exhaustion is inspectable. |
| A19 / v0.6 | All critical operator journeys pass end-to-end tests at 360 px and 1280 px viewport widths and manual keyboard/focus checks; automated accessibility checks have no unresolved serious/critical findings. Publish tool/version and manual scope, not a blanket compliance claim. |
| A20 / v0.7 | All specified role/action and cross-tenant cases deny unauthorized API, worker, artifact, export and AI evidence access; identity/membership revocation is tested. Shared deployments remain gated until this and applicable security checks pass. |
| A21 / v0.8 | Notification fixtures prove bounded retries, deduplication, revoked destinations and safe destination validation. Reports/exports remain tenant-scoped and never include secrets. |
| A22 / v0.9 | Proposed ingestion/load/overload and backup/restore gates in testing strategy pass with published workload, environment and limitations. |
| A23 / v0.9 | Retention/deletion fixtures cover evidence dependencies, artifacts, audit events and backup expiry. No silent dangling evidence reference; any retained tombstone is explicitly labeled. Security scans have no unresolved critical/high findings without a documented, reviewed exception. |

For A12, ingestion receives profiles/metadata rather than requiring all raw rows to travel through the API. Separately measure producer profiling time and full batch-to-finding latency; do not hide that cost. The 60-second target excludes waiting for an upstream batch or missing label, which must be reported separately.

## Operational boundaries

Use UTC internally and display explicit timezones. Track event time and receipt time. Reject malformed inputs with useful errors; bound payload size and retries. Record failed checks as errors rather than healthy results. Core use must not require an external AI API.

Persist metadata, profiles, findings, and audit events with tenant ownership. Avoid storing raw datasets by default. Artifact references must pass authorization; future object storage does not replace database ownership checks. A 30-day metadata retention default is proposed, with separate audit/backup treatment still to decide. Expiry must not silently destroy active investigation evidence. Initial published services bind to localhost and require scoped credentials; this is not a safe public deployment. See [security model](security-model.md), [API contracts](api-contracts.md), [testing strategy](testing-strategy.md), and [operations](operations.md).

## Non-goals and success interpretation

Through v1.0 there is no streaming-first architecture, unjustified Kubernetes, feature store, full orchestration replacement, automatic root-cause proof, autonomous repair, universal connectors, or competitive superiority claim. Streaming/scaling and approved automation are proposed v2.0 directions requiring new requirements. A successful synthetic demonstration establishes correctness for documented scenarios, not general industrial reliability.

See [ML design](ml-design.md) for evaluation definitions and [roadmap](roadmap.md) for scheduling assumptions.

**Phase 02.11 clarification:** v0.7 is the complete organization-management milestone; the organization/workspace ownership model and authorization are foundation requirements before shared access. Proposed roles/scopes follow [database design](database-design.md); none is implemented. Hosted SaaS is a proposed deployment model, not a supported service. Minimal health/settings code does not satisfy product acceptance gates.
