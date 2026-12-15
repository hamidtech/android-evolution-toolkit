# AET Device Registry design

The Device Lab loads JSON and validates it against the [device registry schema](../aet/schemas/device-registry.schema.json) and [profile schema](../aet/schemas/device-profile.schema.json). A profile ID represents a versioned device or generic display identity. A capture references its registry digest, profile, display posture/orientation and accessibility configuration. A local override produces a new profile revision.

| Attribute | Representation and interpretation |
| --- | --- |
| Kind and form factor | Physical or generic profile, with phone/tablet/foldable type. Physical profiles require manufacturer and model |
| Android, memory and OEM | Android API level, RAM in MiB and OEM skin identifier. Unknown values use null and must be reviewed before official baseline selection |
| Display modes | Resolution in pixels, logical DPI, dimensions in dp and integer aspect ratio for each orientation/posture |
| Cutout and insets | Present, absent or unknown cutout, with optional measured insets for the orientation. Capture window insets separately in execution evidence |
| Accessibility | Font scale and explicit accessibility configurations such as screen reader, high contrast, reduced motion and large display |
| Provenance | Source type, reference, observation time and verification status. Field-level sources can be recorded in the verification artifact linked by the profile. Conflicting readings remain unverified until reviewed |
| Approval | Candidate or approved. Approved profiles require a verified source and approval reference. Semantic baseline gates also require applicable values to be verified |

Calculate dp from logical density using `px × 160 / dpi` and document rounding when comparing measured values. Keep display geometry and usable window bounds distinct. Semantic validation must check matching aspect ratio, duplicate orientation/posture entries, valid profile references, plausible units and verified mandatory fields.

Import first validates structural and semantic rules, then stages changes. Reject duplicate IDs with divergent content unless an explicit update is approved, and export canonical sorted JSON. Manual registration uses the same validation path. ADB detection enumerates authorized devices locally, requires an explicitly selected serial for queries, and records OS, display and tool evidence when available. Use read-only queries and record differences between observed and advertised values. Unknown permissions or missing device capabilities become coverage gaps. [Android Debug Bridge](https://developer.android.com/tools/adb)

## Representative selection

1. Enumerate coverage dimensions for supported screen widths, aspect ratios, API bands, orientation, form factor, fold states, OEM behavior, font scales and accessibility modes.
2. Prioritize high-risk scenarios and boundary combinations. Use generic displays to cover geometry, emulators to cover repeatable OS states, and physical devices for hardware/OEM behavior.
3. Choose a small covering set and report redundant profiles, omitted dimensions and overlaps by scenario. Reserve scarce physical devices for gaps that simulation cannot exercise.
4. Verify candidate values from official specifications or reproducible measurements and submit the proposal with sources for explicit review before adoption.

The [synthetic profile](../examples/device-profile.json) demonstrates schema shape. It is marked candidate and synthetic. No commercial model or official baseline is claimed.
