# {{cookiecutter.git_repository}}

Add your description here.

## Installation

Needs [uv](https://docs.astral.sh/uv/).

```bash
$ cd /path/to/{{cookiecutter.git_repository}}
$ # install dependencies with UV
$ uv sync
$ # install pre-commit hooks (needs "git init" command)
$ uv run pre-commit install
```

## Usage

```bash
$ uv run {{cookiecutter.python_package.replace('_', '-')}} hello
$ # or
$ uv run python -m {{cookiecutter.python_package}} hello
```

Both display the given message.

## Development

```bash
$ # check code
$ uv run mypy src/{{cookiecutter.python_package}} tests
$ uv run pylint src/{{cookiecutter.python_package}} tests
$ # test code
$ uv run pytest tests
```

The GitHub Actions workflow (`.github/workflows/`) runs the same commands on pushes and pull requests to `master`.

The pre-commit hooks format the code (black, pycln, isort) and run these commands too. mypy, pylint and pytest are taken from the project environment, so it must be active when committing:

```bash
$ # run all hooks on all files
$ uv run pre-commit run --all-files
$ # commit with the project environment
$ uv run git commit
$ # or activate it once, then use git as usual
$ source .venv/bin/activate
```

## Structure

- `src/{{cookiecutter.python_package}}/`: the package
- `tests/`: pytest tests
- `notebooks/`: Jupyter notebooks (Jupyter is not part of the dependencies)
