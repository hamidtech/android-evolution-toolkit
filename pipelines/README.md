# Pipelines

Run `aet pipeline PROJECT [PROJECT ...]` to collect independent audits in registered workspaces. The pipeline handles up to ten distinct registered projects, keeps each run's state and records partial completion when a project fails. Supply `--policy` to set the shared metric policy. See the [technical specifications](../docs/AET-Technical-Specifications.md).
