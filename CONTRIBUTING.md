# Contributing

Hermes Contributors has a [local developer preview](docs/DEVELOPMENT.md), not a release. The private collaboration service and agent integration are still proposals.

- Read the [product brief](docs/PRODUCT.md), [architecture](docs/ARCHITECTURE.md), and [roadmap](ROADMAP.md).
- Use GitHub Issues to suggest a design change or claim a roadmap item. State the user problem, the smallest change that helps, and how it can be verified.
- Keep early pull requests small. Mark proposals as proposals, and include a reproducible test or demo when adding working behavior.
- Never post credentials, private room transcripts, or identifying data in issues or pull requests. Do not publish sensitive security findings in an issue; use a private reporting channel if one is available.
- The roadmap image is generated from the numbered headings in `ROADMAP.md`. To rebuild it, run `python -m pip install Pillow` then `python scripts/render_roadmap.py` from the repository root. Review the resulting PNG before committing it.
