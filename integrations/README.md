# Integrations

GitHub operations use the explicitly registered repository and local GitHub CLI credentials. Actions preview by default and require `--apply` before changing GitHub or the checkout. `draft-pr --push` additionally permits upload of the Issue worktree branch. Local project audits run without network credentials.

`provider-review` accepts the [provider configuration](../examples/provider.json) and a curated prompt file. It previews the recipient and payload digest. `--send` authorizes that transfer. Configure the credential through the named environment variable. Provider output remains advisory. See [governance](../docs/AET-Traceability-and-Governance.md).
