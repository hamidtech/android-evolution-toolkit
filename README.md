# Android Evolution Toolkit

AET is a local-first toolkit for examining Android projects, recording evidence, prototyping interactions and preparing controlled changes.

## Start locally

Requires Python 3.11 or later. Install from this checkout in a virtual environment. Git enables source revision capture and worktree operations. The device and GitHub commands use ADB and GitHub CLI respectively.

```sh
python -m pip install -e .
aet register demo /path/to/android/checkout
aet inventory demo
aet audit demo
aet history demo
aet serve
```

Open [the local dashboard](http://127.0.0.1:8765/). By default AET keeps its registry and workspaces under `~/.aet`. Set `AET_HOME` or pass `--home` before the subcommand to choose a different registry directory. Use `aet verify-run demo RUN_ID` to verify an audit's artifact hashes. Reports include JSON, Markdown and browsable HTML.

## Workflows

| Workflow | Entry points |
| --- | --- |
| Discovery and offline validation | `aet discover PATH`, `aet validate CONTRACT FILE` |
| Device profiles | `aet device-import demo examples/device-profile.json`, `aet device-coverage demo`, `aet adb-devices`, `aet adb-profile --help` |
| Web Twin and test fixtures | `aet twin examples/twin.json twin.html`, `aet fixture examples/scenario.json`, `aet twin-test examples/twin.json examples/scenario.json` |
| Native instrumentation, PNG regression and parity | `aet native-test --help`, `aet visual --help`, `aet parity --help` |
| Trace, benchmarks and multiple project audits | `aet impact --help`, `aet benchmark-import --help`, `aet pipeline demo`, `aet plan-run examples/plan.json` |
| GitHub and native worktrees | Register with `--repository OWNER/REPO`. Use `issue-create`, `worktree`, `commit` and `draft-pr` to preview actions. Pass `--apply` for the chosen action and `--push` only when uploading the worktree branch |
| Optional provider review | `aet provider-review CONFIG PROMPT` previews a bounded transfer of a curated prompt. Explicit `--send` permits it |

For GitHub writes, authenticate `gh` for the authorized repository and configure Git author identity. Install native instrumentation on the test device before running `native-test`. The device registry ships with a synthetic candidate profile. The dashboard shows registered projects and audit history. Worktree, device and provider actions run through the CLI.

```sh
python -m unittest discover -s tests -v
```

## Foundation documents

| Area | Document |
| --- | --- |
| Boundaries and 24 module contracts | [AET-Master-Architecture.md](docs/AET-Master-Architecture.md) |
| Product scope and acceptance | [AET-Product-Requirements.md](docs/AET-Product-Requirements.md) |
| Local execution and data contracts | [AET-Technical-Specifications.md](docs/AET-Technical-Specifications.md) |
| MVP sequence and open decisions | [AET-Development-Roadmap.md](docs/AET-Development-Roadmap.md) |
| Security and data handling | [AET-Security-and-Privacy.md](docs/AET-Security-and-Privacy.md) |
| Verification and test layers | [AET-Testing-Strategy.md](docs/AET-Testing-Strategy.md) |
| Device profiles and coverage | [AET-Device-Registry-Design.md](docs/AET-Device-Registry-Design.md) |
| Evidence, scoring and benchmarking | [AET-Audit-and-Benchmark-Methodology.md](docs/AET-Audit-and-Benchmark-Methodology.md) |
| Change lineage and approvals | [AET-Traceability-and-Governance.md](docs/AET-Traceability-and-Governance.md) |
| Framework extension boundary | [AET-Framework-Adapter-Contract.md](docs/AET-Framework-Adapter-Contract.md) |

Start contributing with [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).


## License and citation

AET uses [Apache-2.0](LICENSE). Preserve the project attribution in [NOTICE](NOTICE) when redistributing under the license. Please reference [Android Evolution Toolkit](https://github.com/hamidtech/android-evolution-toolkit) when using AET in documentation or research. Citation metadata is available in [CITATION.cff](CITATION.cff).

**Made with ❤️ Hamid**
