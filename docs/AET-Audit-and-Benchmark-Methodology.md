# AET audit and benchmark methodology

Run a versioned plan against an identified source revision, workspace config and tool set. Checks declare requirements, expected outputs and evidence acquisition. The finding categories cover functional quality, UI/UX, accessibility, responsive design, device compatibility, architecture, code quality, performance, security, privacy, dependencies, localization, test coverage, feature gaps, regression, competitive comparisons, parity and release readiness. Automated checks use bounded, authorized evidence collection. Manual observations record reviewer, conditions and timestamp.

Use the [finding schema](../aet/schemas/finding.schema.json) for ID, classification, description, evidence path and digest, severity, confidence, user impact, steps, recommendation, effort, acceptance criteria, tests and proposed or linked Issue. Keep severity and confidence separate. Use critical for immediate unacceptable release or user impact, high for material impact, medium for impaired operation with a workaround, low for localized quality concerns and informational for context. Require measured or attributable evidence and escalate confidence when independently reproduced. Effort is a coarse relative size, with unknown allowed.

## Scoring

Each configured metric defines ID, category, unit, collection method, normalization to 0–100, positive weight, applicable scope and evidence requirements. Version and freeze that policy per run. Represent missing measurements as `not_measured`, with a reason and no numeric score. If a policy excludes a metric from the applicable set, record the exemption and rationale before the run.

`coverage = measured applicable weight / total applicable weight`

`health = sum(measured score × weight) / measured applicable weight`

Report health as null if no measurements exist or measured coverage is below the configured minimum. Report coverage as zero when no applicable metrics are configured, with a configuration reason in the run diagnostics. Round for display only. For example, measured scores 80 and 60 with weights 2 and 1 yield 73.33. A fourth unit of applicable weight that remains unmeasured brings coverage to 75%. Compare trends only on compatible policy revisions, declared scope and conditions. Keep blocking findings and mandatory release gates visible independently of the health score.

## Benchmarks

Define scenario, target product/version, device, region/language where relevant, data set and measurement method before comparing. Use attributable sources and dates. Keep verified facts, unverified claims and AI recommendations distinct in the [benchmark observation schema](../aet/schemas/benchmark-observation.schema.json). Record observation date, environment and methodology with evidence. Flag incompatible conditions and missing observations. Use quantities only when the protocol supports the comparison.

Acceptance requires valid findings with traceable evidence, reproducible arithmetic, explicit coverage and missing data, and reviewable benchmark references.
