# ML design and evaluation plan

Status: planned research and engineering design, reviewed 2026-12-09. No datasets, trained models, experiment runs, or measured results exist in this repository. Numerical release gates are in [product requirements](product-requirements.md).

## Research discipline

A baseline is a simple reference method that a more complex method must justify improving upon. An experiment compares methods under a controlled protocol; a production decision also considers runtime, interpretability, maintenance, and failure behavior. Industry ML work needs both: a high offline score is insufficient if the system leaks future information or cannot operate reliably.

Keep exploratory work in `experiments/forecasting/`, `experiments/anomaly_detection/`, and `experiments/drift_detection/`. Keep shared scenario definitions and scoring protocols in `evaluation/`. Move a selected implementation into a backend module only after review. These are target directories, not current files.

Every experiment should record: question, hypothesis, method/configuration, data generator version, seed, scenario manifest, input checksums, time splits, runtime/dependency versions, code revision when available, metrics, uncertainty, compute cost, failures, and limitations. Use MLflow for demonstration experiment tracking when introduced; small manifests and safe summaries belong in Git, large artifacts do not.

## Synthetic retail demonstration

Generate store/product/time observations with known trend, weekly seasonality, promotions, count variability, and optional intermittent demand. Keep initial scale small. Split the generator's business process from its failure injector so healthy variation is not automatically labeled anomalous.

The demonstration produces datasets, forecasts, and delayed actuals. The platform receives generic assets, observations, profiles, predictions, and labels. A scenario manifest records injected cause, affected assets, onset/end, expected signals, permitted delay, and incident group. Include a second small non-retail contract fixture later to test domain independence.

Controlled scenarios should include failed execution, missing batch, retry success, null spike, duplicate rows, out-of-range values, added/removed/type-changed columns, volume spike/drop, flatline, gradual trend shift, category-mix change, seasonal change, and model degradation. Include healthy promotions, unrelated concurrent failures, late/out-of-order events, missing lineage, and absent labels as negative or ambiguous controls.

Synthetic labels are useful because the injected cause is known. They can over-simplify production behavior and favor detectors that resemble the injector. Vary injection shape and intensity, reserve unseen combinations, and avoid claiming real-world accuracy from these experiments.

## Anomaly detection comparison

Initially detect anomalies in batch-level metric series such as row count, missing-value fraction, duration, and forecast error. Do not confuse metric-window anomalies with individual bad rows. Define separate tasks and labels if row-level outlier detection is explored.

| Candidate | How it works | Advantages | Limitations and proposed role |
|---|---|---|---|
| Fixed threshold | Compare a metric with a configured bound | Clear operational meaning, no training history | Requires domain policy, insensitive to changing normal ranges; mandatory baseline |
| Z-score | Standardize distance from historical mean by standard deviation | Simple and inexpensive | Sensitive to outliers, nonstationarity, and skew; compare as a baseline |
| Interquartile Range (IQR) | Compare with historical quartile fences | More robust than mean/standard deviation | Window size and seasonality matter; small windows give unstable quartiles |
| Median Absolute Deviation (MAD) | Scale deviation from historical median by median absolute deviation | Robust and interpretable | Zero MAD and seasonality require explicit handling; strong initial candidate |
| Isolation Forest | Random partitions tend to isolate unusual observations in fewer splits | Nonlinear, multivariate candidate | Needs representative history and threshold calibration; explanations are less direct; mandatory experiment |
| Local Outlier Factor (LOF) | Compare local density with neighboring observations | Can identify locally unusual points | Sensitive to scaling, neighbors, and dimensionality; evaluate novelty mode for unseen windows rather than transductive scoring |

Fit statistics and scalers on historical training windows only. Rolling scores must use history preceding the evaluated observation. For multiple metrics, define the feature vector, scaling, missing values, and dimensionality consistently. Fixed operational bounds may differ from learned thresholds but must be declared before final evaluation.

Handle zero variance/MAD explicitly: equal values are not anomalous; a changed value uses a documented fallback or configured bound. Insufficient history yields an `insufficient_data` state, not a normal result. Compare optional seasonal stratification or residualization when a plain rolling baseline fails; do not add complexity without evidence.

Both Isolation Forest and Local Outlier Factor must appear in the comparison alongside fixed threshold, Z-score, IQR and MAD, even if a simpler method is selected. A method may prove unsuitable; record that finding rather than hiding it. Select production methods using held-out effectiveness, false-alert burden, detection delay, cost and explanation quality. There is no predetermined winner.

## Metrics and fair comparison

Use precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2PR/(P+R), and false-positive rate = FP/(FP+TN). Report undefined denominators explicitly; do not silently convert them into perfect scores.

Define a healthy window as a predeclared unit such as one asset/batch, then report window-level false-positive rate. For event-level scoring, count a true positive only when the correct affected asset receives a finding within the declared detection window. Deduplicate repeated alerts from one episode and report both window-level and incident-level metrics. Do not use point-adjusted scoring that credits every point after detecting only one point in a long event.

Measure detection latency from event onset to the first qualifying finding. Separately report batch waiting time, producer profiling time, queue wait, computation time, and persistence time. Summarize median/p95 and undetected events; computing latency only on successful detections can conceal misses. Keep accelerated simulated event-time latency distinct from wall-clock execution latency.

Compare methods using the same scenarios, splits, seeds, feature inputs, and tuning budget. Tune on validation windows, freeze thresholds, and evaluate once on held-out scenarios. Report results by scenario family and severity, not just an aggregate score. Use repeated seeds and confidence intervals clustered by scenario where windows are dependent. Describe the interval method and sample size. No metric table should contain invented values.

## Statistical drift detection

Drift compares a reference distribution with a current window. Numeric candidates include the two-sample Kolmogorov-Smirnov (KS) test plus Wasserstein distance as an effect-size measure. KS compares empirical cumulative distributions; Wasserstein describes how far values must move. For categorical features, compare category proportions with a distance measure such as Jensen-Shannon distance; use a significance test only when its count assumptions hold.

Alternatives include PSI, permutation tests, or learned multivariate detectors. PSI is sensitive to binning; univariate tests can miss changed feature relationships. No single method covers all shifts. Initial scope is transparent univariate detection, with multivariate methods deferred.

Version reference windows and category/bin definitions. Fit bins on reference data only; define unseen-category and rare-category handling. Normalize distances when comparing features on different scales. Set minimum sample counts from method assumptions and power experiments; the exact counts remain proposed. Missingness and schema change are separate signals.

Require both a practically meaningful effect and the declared significance criterion where a p-value is used. Apply a predeclared multiple-testing strategy such as Benjamini-Hochberg within a defined batch family; it does not automatically control false alerts across repeated time windows. Assess repeated monitoring empirically and consider persistence/cooldown rules, reporting their effect on delay.

The standard two-sample KS test assumes independent samples from continuous distributions. Repeated store/product observations and discrete counts can violate those assumptions. Document the sampling unit, inspect dependence/ties, and use appropriately designed resampling or distance-based thresholds when assumptions fail; do not present an unqualified p-value as calibrated evidence.

Evaluate healthy same-process windows, gradual and abrupt shifts, category appearance, sample-size changes, seasonal variation, and increasing shift magnitudes. Define a material shift in generator parameters before running evaluation; choose the healthy false-positive denominator and report statistical power. Drift does not prove concept drift or model failure.

## Forecasting and performance monitoring

Start with last-value and seasonal-naive forecasts. Add a simple linear lag-feature model and XGBoost as candidates. Seasonal-naive repeats the corresponding prior seasonal value; it is a meaningful reference for retail demand. XGBoost can model nonlinear feature relationships but needs careful feature construction and does not remove the need for simple comparisons.

Use chronological train/validation/test splits and rolling-origin backtests. Each forecast uses only information available at its forecast origin. Shift lags and rolling features correctly; prevent rolling windows from including the target. Fit transforms on training data. Promotions must be known at prediction time if used as inputs. For multi-horizon forecasts, purge overlapping labels where necessary and report metrics by horizon and segment.

Report MAE, RMSE, and WAPE = sum(abs(actual-prediction))/sum(abs(actual)). WAPE is undefined when the denominator is zero. MAPE is unsuitable as the primary metric with zero demand. Weighting and aggregation must be explicit; aggregate improvements can hide poor performance on low-volume products.

Monitor prediction identity, model version, forecast origin, target time/horizon, and segment. Join delayed actuals using a stable prediction/target key with explicit duplicate/correction rules. Report label coverage, eligibility age, and finalized versus provisional windows. Compare performance only across comparable horizons/cohorts; low coverage is a warning, not evidence of healthy performance.

Evaluate degradation against both a fixed reference and the seasonal-naive baseline where relevant. Use minimum labeled-window policies and sustained breaches to reduce noise. Inject feature corruption, target-process changes, stale models, and missing actuals. A candidate forecast may fail to beat the baseline; publishing that outcome is valid research.

## Incident correlation

Full lineage, downstream impact and correlation evaluation are v0.5; simple run-linked finding groups can exist earlier. Graph traversal must remain tenant-scoped and handle cycles, missing edges and bounded exploration.

Begin with rules over run identity, declared lineage, event-time proximity, and signatures. Evaluate pairwise grouping precision/recall against manifest incident groups. Report over-merging and fragmentation, singleton handling, and ambiguous cases separately. Include independent failures at the same time, delayed arrivals, retry chains, and absent edges. Correlation quality must be evaluated independently of detector quality, then end to end.

## AI investigation and agentic workflow

Planned for v0.5: use a bounded workflow, potentially LangGraph with Gemini, to retrieve evidence, form ranked hypotheses, check support, and return a structured report. A graph makes state and transitions explicit; an ordinary function pipeline is a simpler alternative if dynamic investigation adds no measured benefit.

Tools expose allowlisted evidence reads with payload/time budgets. No arbitrary SQL, shell, network browsing, or remediation execution. Treat logs and dataset strings as untrusted evidence, never instructions. Snapshot evidence IDs and hashes so a report can be audited after live state changes. Redact secrets and sensitive fields before provider calls; external transfer requires explicit configuration.

Output should include incident/evidence IDs, observations, ranked hypotheses, supporting and contradicting evidence, missing evidence, qualitative confidence, and proposed human-reviewed actions. Confidence wording is not a calibrated probability. An unsupported cause must not be presented as fact. Provider failure returns an unavailable status without blocking core checks.

Compare against a deterministic incident-summary baseline. Use at least 20 held-out independent scenarios spanning clear, ambiguous, missing-evidence, and no-cause cases. Repeat AI trials; record model identifier, prompt/workflow version, parameters, token/cost observations, and latency. Score valid citations, supported factual claims, top-three cause accuracy where a cause is identifiable, abstention quality, and action usefulness with a predefined human rubric. Report no-cause handling separately rather than forcing a root cause.

Include wrong or missing lineage, contradictory observations, prompt-injection strings, provider timeout, and rate limits. Avoid an LLM-only judge as the sole ground truth; manual review and known scenario causes are required. Human-approved recommendation records do not authorize action execution.

## Tenant isolation and developer ownership

Scope datasets, reference windows, model versions, experiment links, artifacts, predictions/actuals and AI evidence to an authorized tenant. Do not mix tenants when fitting baselines or retrieving examples. Authorize external-provider transfer; a shared provider does not grant shared evidence access. Retention must preserve or explicitly expire reproducibility evidence. Deterministic statistics and metrics stay outside the LLM.

**LEARN FIRST:** explain assumptions, mathematics and failure modes. **DO IT YOURSELF:** when authorized, the owner implements experiment definitions, metrics and controlled scenarios, then submits work before integration. **GUIDED SUPPORT** provides progressive hints; complete implementations require explicit request. Use tested production libraries where appropriate; keep educational variants separate. **REVIEW AND VERIFY** records measured results; **INTERVIEW READY** requires explaining baselines, leakage and uncertainty. See [AGENTS.md](../AGENTS.md) and [testing strategy](testing-strategy.md).

## Method references

Reviewed 2026-12-09; these explain methods, not PipeSentinel results or selected package versions:

- [scikit-learn: novelty and outlier detection](https://scikit-learn.org/stable/modules/outlier_detection.html), including Isolation Forest and the distinction between LOF outlier and novelty use.
- [SciPy: two-sample KS test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html), including sampling assumptions.
- [Forecasting: Principles and Practice, forecaster's toolbox](https://otexts.com/fpp3/toolbox.html), covering benchmark forecasts and time-series evaluation.
