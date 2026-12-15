# AET testing strategy

```sh
python -m unittest discover -s tests -v
```

The current suite exercises CLI discovery, workspace isolation, source inventory, static and attested audits, history integrity, local HTTP routing, device profiles, Web Twin behavior, deterministic fixtures, PNG diffs, trace impact, worktree commits and the provider preview. Test inputs are synthetic. Live Android devices, GitHub apply operations and provider requests require separate authorized environments.

| Layer | Planned evidence | Acceptance |
| --- | --- | --- |
| Core and contracts | Schema fixtures, compatibility versions, reference integrity and cancellation state transitions | Valid artifacts pass, invalid artifacts fail precisely, and a partial run never appears successful |
| Adapter conformance | Fixtures spanning Java, Kotlin, mixed Android, Compose, XML, custom Gradle layout and unsupported projects | Stable relative observations with explicit low confidence or missing prerequisites |
| Workspace and integration | Temporary projects, locks, injected IO failures and mocked GitHub/provider ports | Source remains untouched by read-only work, interrupted writes recover, and remote retries avoid duplicate Issues |
| Device and functional | Authorized ADB and emulator runs, deterministic scenarios and isolated fixtures | Repeatable outcome per profile, clear unavailable states, and evidence for each assertion |
| Visual, responsive and accessibility | Captures with environment metadata, reviewed baselines, semantic assertions and manual screen-reader records | Fixed viewport, font scale and animation settings where supported. Significant diff or missing evidence remains visible |
| Report and dashboard | Golden normalized artifacts and browser tests | JSON, Markdown and HTML agree on run ID, gates, scores and evidence. Untrusted strings render as text |
| Privacy and release governance | Escaping, traversal, egress, secret handling, approval and replay tests | Mutation scopes and destinations are enforced. Readiness never initiates publication |

Record tool versions, source commit and workspace config digest. Record scenario seed, device conditions and approved thresholds when applicable. Use a reviewed baseline for image comparisons, with reasons for masks and tolerance. Retry flaky instrumentation explicitly and retain all attempts. Quantify missing measurements and exempt cases. Android SDK, network, authenticated GitHub and physical devices are opt-in integration jobs. A candidate release needs clean supported fixture runs and evidence for mandatory device and security gates.
