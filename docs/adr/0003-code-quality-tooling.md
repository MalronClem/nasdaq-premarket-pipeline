# ADR 0003: Code quality tooling

Status: Accepted · Date: 2026-12-02

## Context

- Running ruff by hand is easy to forget, so bad code can reach the repo
- The repo is public: a committed secret stays in git history forever
- Notebook outputs may contain Databento data, which must not be published, but are useful locally

## Decision

- **ruff** for lint and format, rules in `pyproject.toml` (`E`, `W`, `F`, `I`, `B`, `UP`, `S`, `PD`, line length 100)
- **pre-commit** runs before each commit: ruff, whitespace and end-of-file fixes, YAML check, large files, private keys
- **nbstripout git filter** removes notebook outputs from commits only, local files keep them
- **GitHub Actions** on every push and pull request to `main`: `nbstripout --verify` on notebooks, then pre-commit
- **pytest and mypy**: added with the first Python module (v0.2)

## Alternatives rejected

- **flake8 + black + isort**: three tools and configs, ruff does the same in one and is much faster
- **nbstripout as a pre-commit hook**: strips outputs from the file on disk, so they are lost locally after each commit
- **pytest now**: no production `.py` file to test yet

## Consequences

- The git filter is local: run `uv run nbstripout --install` after each clone (README), CI catches it if forgotten
- ruff version must match in `uv.lock` and `.pre-commit-config.yaml`, so local, hooks and CI give the same results
- CI uses `uv sync --locked`: it fails if `uv.lock` is out of date
