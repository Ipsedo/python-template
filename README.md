# python-template

My [cookiecutter](https://github.com/cookiecutter/cookiecutter) template for Python projects managed with [uv](https://docs.astral.sh/uv/).

## Generated project

- `pyproject.toml` and `uv.lock`: uv project with mypy, pylint, pytest and pre-commit as dependencies
- `src/<python_package>/`: the package (src layout), with a command line script declared in `[project.scripts]`
- `tests/`: pytest tests
- `notebooks/`: Jupyter notebooks (Jupyter is not part of the dependencies)
- `.pre-commit-config.yaml`: end-of-file-fixer, trailing-whitespace, check-toml, check-yaml, mixed-line-ending, black, pycln and isort hooks, then mypy, pylint and pytest
- `.github/workflows/`: GitHub Actions workflow running mypy, pylint and pytest on pushes and pull requests to `master`
- `.gitignore` and `README.md` (installation, usage and development commands of the project)

The template itself is in `{{cookiecutter.git_repository}}/`, its variables are in `cookiecutter.json`.

## Usage

```bash
$ # without installing cookiecutter
$ uvx cookiecutter https://github.com/Ipsedo/python-template
$ # or with cookiecutter installed (pip install cookiecutter)
$ cookiecutter https://github.com/Ipsedo/python-template
$ # answer prompt
```

The project is created in the current directory, in a directory named after `git_repository`.

A local clone works the same way, and `--no-input` skips the prompt (defaults are used unless `variable=value` is given):

```bash
$ uvx cookiecutter --no-input /path/to/python-template git_repository=other-repo python_package=my_other_pkg
```

## Variables

| Variable | Default | Used for |
| --- | --- | --- |
| `git_repository` | `my-repository` | name of the generated directory, title of its README |
| `python_package` | `my_package` | name of the Python package (`src/<python_package>/`), must be a valid module name; with `_` replaced by `-`, name of the project in `pyproject.toml` and of its command line script |
| `author` | `Samuel Berrien` | author in `pyproject.toml` |

## Template CI

`.github/workflows/template-ci.yaml` generates a project with the default values, then `.github/scripts/run_generated_ci.py` executes the `run:` steps of the workflow of the generated project, so its commands are not copied here.

The `uses:` steps of the generated workflow are not replayed: Python is set up by the template workflow, and the script fails if `python` is not the version the generated workflow asks for. It also fails on `${{ ... }}` expressions, `if:` conditions and `strategy:` matrices instead of ignoring them.

To run it locally, from the root of this repository (the generated CI uses pip, hence `--seed`; `--python` must be the version set up by the generated workflow):

```bash
$ WORKDIR="$(mktemp -d)"
$ uv venv --seed --python 3.14 "$WORKDIR/venv"
$ source "$WORKDIR/venv/bin/activate"
$ python -m pip install -r requirements.txt
$ python -m cookiecutter --no-input --output-dir "$WORKDIR/generated" .
$ python .github/scripts/run_generated_ci.py "$WORKDIR"/generated/*/
```
