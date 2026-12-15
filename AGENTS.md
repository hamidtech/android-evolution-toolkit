# Working on AET

- Start with read-only inspection. Link changes to a GitHub Issue before implementation and work on an isolated branch.
- Ask for explicit human approval before merge, release, deployment, or destructive actions.
- Keep application sources, project workspaces, real fixtures, secrets and generated project evidence outside this repository.
- Keep Android conventions inside the Native Android adapter. Introduce new capabilities through explicit adapter and module contracts.
- Update affected schemas, examples and acceptance criteria together. Record compatibility implications for persisted artifacts.
- Verify the changed behavior and report what was exercised. Mark unimplemented capabilities as planned and uncollected observations as `not_measured`.
- Review a proposed third-party dependency for function, license, maintenance, compatibility, outbound data and replacement cost before adoption.
