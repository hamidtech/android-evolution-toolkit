# Android Evolution Toolkit

Android Evolution Toolkit (AET) is a local toolkit for developers and maintainers of existing Android apps. Point it at your app's checkout to inspect how the project is organized, run an evidence-based audit, and review the results in a browser. For UI changes, use a Web Twin to explore an approved interaction flow in HTML and carry the design tokens, states, and acceptance criteria into your native implementation.

Install AET alongside your app. It works with the project directory you already use and keeps its registry, audit history, and reports in a separate workspace. The first audit works locally with Python and a checkout. ADB is for device workflows, and GitHub CLI is for optional GitHub operations.

## Use AET on your project

Use Python 3.11 or later and Git. Replace the example app path with the root of your Android checkout, usually the folder containing `settings.gradle` or `settings.gradle.kts`. `my-app` is the name you want AET to use for the project.

### Windows PowerShell

```powershell
git clone https://github.com/hamidtech/android-evolution-toolkit.git
cd android-evolution-toolkit
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\aet.exe register my-app "C:\Projects\My Android App"
.\.venv\Scripts\aet.exe audit my-app
.\.venv\Scripts\aet.exe serve
```

### macOS and Linux

```sh
git clone https://github.com/hamidtech/android-evolution-toolkit.git
cd android-evolution-toolkit
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/aet register my-app "/path/to/my-android-app"
.venv/bin/aet audit my-app
.venv/bin/aet serve
```

Open [the local dashboard](http://127.0.0.1:8765/), select **my-app**, and open the latest audit. The report includes the checks run, findings with evidence references, and **Not Measured** entries for checks without evidence. The audit command prints the run ID. By default, find its JSON, Markdown, and HTML files in `~/.aet/workspaces/my-app/history/<run-id>/`.

Use `--workspace PATH` on first registration to place that project's files elsewhere. Use `AET_HOME` or `aet --home PATH …` to select a different registry. Run the same commands with a different project ID and checkout to keep each app's evidence and history separate.

## Use the output in your Android workflow

1. **Understand the checkout.** Run `aet inventory my-app` to inspect module and source signals for Kotlin, Java, Compose, and XML Views. Treat these as file-based observations when the project uses custom source sets or Gradle conventions.
2. **Review and reproduce findings.** Open the audit and follow its evidence references. Run `aet verify-run my-app <run-id>` to check artifact hashes. Create or link an Issue for changes you decide to pursue.
3. **Prototype a UI change.** Try `aet twin examples/twin.json twin.html` and open the HTML file. Use `aet twin-test examples/twin.json examples/scenario.json` to check the sample state transitions. Replace the synthetic inputs with your reviewed spec and scenarios. Run `aet twin-handoff SPEC.json` to extract the requirements, tokens, components, and states for your Android change.
4. **Compare results.** Run a new audit after your native change and review it alongside the earlier run. Use device profiles, instrumentation results, or PNG comparisons to verify the behavior that matters to your app.

These examples use `aet` for brevity. Use the executable path from the install steps when the virtual environment is inactive.

## Optional workflows

| Goal | How to start |
| --- | --- |
| Profile devices and inspect coverage | Try `aet device-import my-app examples/device-profile.json` and `aet device-coverage my-app`. Use `aet adb-devices` and `aet adb-profile --help` for an authorized device. The example profile is synthetic. |
| Verify native, visual, or cross-target behavior | Use `aet native-test --help`, `aet visual --help`, and `aet parity --help`. Native tests require instrumentation already installed on the selected device. |
| Assess change impact or track benchmarks | Use `aet impact --help` and `aet benchmark-import --help`. |
| Audit several apps | Use `aet pipeline my-app another-app` or adapt [the job plan](examples/plan.json) for `aet plan-run`. |
| Open Issues and draft PRs | Register with `--repository OWNER/REPO`, authenticate `gh`, and configure Git author identity. Preview `issue-create`, `worktree`, `commit`, or `draft-pr` before using `--apply`. Branch upload requires `--push`. |
| Review a curated prompt with an external provider | `aet provider-review CONFIG PROMPT` previews the destination and payload digest. Use `--send` to authorize the transfer. |

See the [roadmap](docs/AET-Development-Roadmap.md) for scope and further work. Run `python -m unittest discover -s tests -v` to check AET itself.

## Documentation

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
