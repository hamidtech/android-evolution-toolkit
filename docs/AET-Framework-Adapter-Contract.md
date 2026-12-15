# AET framework adapter contract

The core selects adapters by stable ID and checks the declared contract version and capabilities. Each adapter owns framework conventions, command construction, evidence decoding and mapping of framework-specific failures to core outcomes. Unknown capabilities return an explicit unsupported outcome.

| Capability | Input | Output | CLI entry point or design scope |
| --- | --- | --- | --- |
| `discover(root)` | Resolved local checkout | Versioned `Discovery` with relative path observations, confidence and warnings | `aet discover` for conventional Native Android layouts |
| `inventory(project, grants)` | Discovered project, allowed probes, execution context | Modules, build variants, screens, resource links, toolkit markers and evidence | `aet inventory` for conventional source evidence. Build variants and screen graph are design scope |
| `prerequisites(project, task)` | Project and capability request | Tool versions, availability and missing prerequisites | Planned |
| `plan_execution(task, target)` | Versioned scenario, variant, device reference, grants and timeout | Tool plan with executable, argument array, working directory and data scope | Planned |
| `execute(plan, grants)` | Authorized plan and artifact sink | Outcome, exit/truncation status and evidence references | `aet native-test` for bounded ADB instrumentation |
| `map_native_change(approved_spec)` | Requirements, tokens, components, acceptance criteria and worktree scope | Native implementation plan, mapped files and verification tasks | Planned |

The [Python contracts](../aet/contracts.py) define the current `DiscoveryAdapter` signature and discovery data. Later capabilities return typed envelopes with observed time, run ID, artifact references, warnings and stable error codes for unsupported, invalid input, unauthorized, timeout, failed dependency or partial collection. Adapters must neither change Git refs nor transmit data directly. Core grants and the integration ports mediate those operations. Discovery works offline and avoids invoking tools.

A Native Android inventory distinguishes build scripts, Java/Kotlin sources, Compose evidence, XML resources and hybrid screens in Kotlin/Java projects. Adapter compatibility coverage should include minimal Kotlin+Compose, Kotlin+XML, Java+XML, mixed Java+Kotlin, and invalid/unsupported projects. Framework-specific fields stay in versioned extensions. Flutter and React Native can advertise supported capabilities independently and use the same conformance tests.

## Web Twin handoff

```mermaid
flowchart TD
    A["Approved specifications"] --> B["Web Twin"]
    A --> C["Native change plan"]
    B --> D["Scenario evidence"]
    D --> E["Parity assessment"]
    C --> F["Android implementation"]
    F --> G["Native verification"]
    G --> E
```

The twin carries design tokens, component states, responsive behavior and interaction contracts through stable IDs. Scenarios exercise success, empty, loading, error and keyboard/accessibility states where applicable. Capture viewport, scenario revision and result. Each native plan links the reviewed requirement, tokens, component specs, test criteria and evidence, with native toolkit mappings reviewed in context. Implement native Kotlin/Java and Android UI from the approved behavior and specifications. No React-to-Kotlin conversion is part of the adapter contract.
