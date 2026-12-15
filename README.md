# Android Evolution Toolkit

AET is a local-first toolkit for inspecting and improving Android products. The foundation provides read-only Native Android discovery and offline validation of versioned data contracts. See the [roadmap](docs/AET-Development-Roadmap.md) for planned capabilities.

## Run the foundation

Requires Python 3.11 or later and the `jsonschema` package. From this checkout:

```sh
python -m pip install -r requirements.txt
python -m aet discover /path/to/android/checkout
python -m aet validate device-profile examples/device-profile.json
python -m aet validate project examples/project.json
python -m unittest discover -s tests -v
```

Discovery reports signals from conventional Gradle and Android source layouts. JSON goes to stdout and errors go to stderr. It works without Gradle, ADB, credentials or a network connection. See [technical specifications](docs/AET-Technical-Specifications.md) for detection limits, output and exit codes.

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
