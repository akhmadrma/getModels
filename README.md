# getModels

A Poetry-managed Python CLI project using Typer.

## Requirements

- `pyenv`
- `poetry`
- Python `3.12.13` installed in pyenv

## Setup

```bash
pyenv install 3.12.13
pyenv local 3.12.13
poetry env use "$(pyenv which python)"
poetry install
```

This project keeps its virtual environment inside the repository as `.venv/`.

## Run

```bash
poetry run getmodels --help
poetry run python -m getmodels --help
```
