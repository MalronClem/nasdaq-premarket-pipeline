# Nasdaq premarket pipeline

[![CI](https://github.com/MalronClem/nasdaq-premarket-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/MalronClem/nasdaq-premarket-pipeline/actions/workflows/ci.yml)

Daily pipeline that collects Nasdaq 100 market data and produces a pre-market brief before the US open.

Status: work in progress, setting up the local infrastructure.

## Setup

```bash
uv sync
uv run pre-commit install
uv run nbstripout --install
```
