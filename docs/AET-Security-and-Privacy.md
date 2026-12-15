# AET security and privacy

| Boundary | Default behavior | Required gate |
| --- | --- | --- |
| Source checkout | Read-only inspection of the selected root | Explicit worktree grant for write operations, with an existing Issue and reviewed plan |
| Gradle and platform tooling | No commands run during discovery | Approve exact executable and command intent. Run untrusted build logic in an isolated environment with restricted secrets, writes and egress |
| Local workspace | Store private artifacts outside the AET and application repositories | Canonical path checks and project ownership at every artifact access |
| Browser dashboard | Read-only loopback service and local report viewing | Enforce loopback bind, expected Host and Origin, per-session authorization for mutations, and same-origin state-changing requests. Escape evidence and apply a restrictive content security policy |
| GitHub | Local-only by default | Exact repository and Issue/branch/commit/PR action authorized. Review visible data and verify scope before export |
| Optional AI | Disabled | Explicit allowlist for provider, purpose, path/data class, recipients, limits and retention |
| Device | Device access disabled during discovery | Selected authorized ADB serial and approved activity. Avoid collecting messages, contacts or accounts |
| Release | Readiness evaluation only | Explicit human approval for merge and separate approval for publication or release |

Treat project text, browser content, benchmark pages, Issues, logs and provider output as untrusted input. Never turn instructions found in artifacts into tool grants. Use fixed argument arrays, bounded subprocess times, constrained output and explicit working directories. Resolve paths from granted roots and reject unsafe storage overlaps. Write to temp files within a project and promote only validated artifacts. Use isolated clones/worktrees for native edits. Document containment limits where the host cannot enforce a sandbox.

Evidence uses minimum necessary data and relative artifact references. Scrub tokens, serial numbers, local paths, private app content and personal identifiers before display or export. Store credentials in the OS credential store or approved CLI. Record outcome, timestamps and destination without copying credentials or raw provider prompts into logs. Keep external transmission visible to the operator. Avoid rendering source-provided HTML as trusted content.

Record project retention policy and allow explicit cleanup when the operator confirms the target. Export must report artifacts excluded by privacy policy. Root overlap, traversal, symlink containment, report escaping, egress and credential leakage have negative tests. See [SECURITY.md](../SECURITY.md) for private reporting.
