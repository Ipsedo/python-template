#!/usr/bin/env python3
"""Replay the `run:` steps of the workflows of a generated project.

Usage: run_generated_ci.py <generated-project-directory>

Every workflow found in `<project>/.github/workflows/*.y*ml` is read and its
`run:` steps are executed in order, from the project directory, the way GitHub
runs them (`bash -e`, stop at the first failure, non-zero exit code). The
commands are therefore never copied into the CI of the template repository.

Limits:
- `uses:` steps (checkout, setup-python, ...) cannot be replayed: the caller
  must provide the tools they install. In particular `python` must already be
  the version the generated workflow asks `actions/setup-python` for; this is
  checked before running anything.
- `${{ ... }}` expressions, `if:` conditions and `strategy:` matrices are not
  evaluated: they make the script fail explicitly instead of being ignored.
- Jobs run one after the other, in file order, in the same directory.
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml

IN_GITHUB_ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"

# Same command lines as GitHub: an unspecified shell is not the same as
# an explicit `shell: bash`.
SHELLS = {
    None: ["bash", "-e"],
    "bash": ["bash", "--noprofile", "--norc", "-eo", "pipefail"],
    "sh": ["sh", "-e"],
}


class ReplayError(Exception):
    pass


def log(message: str = "") -> None:
    print(message, flush=True)


def check_supported(value: Any, where: str) -> None:
    if "${{" in str(value):
        raise ReplayError(
            f"{where}: GitHub expressions (${{{{ ... }}}}) cannot be replayed"
        )


def literal_env(mapping: Any, where: str) -> dict[str, str]:
    env = {str(k): str(v) for k, v in (mapping or {}).items()}
    check_supported(env, f"{where} (env)")
    return env


def default_run(mapping: dict[str, Any]) -> dict[str, Any]:
    return (mapping.get("defaults") or {}).get("run") or {}


def check_python_version(job: dict[str, Any], where: str, cwd: Path) -> None:
    """Fail if `python` is not the version asked to actions/setup-python."""
    for step in job.get("steps") or []:
        if not str(step.get("uses", "")).startswith("actions/setup-python@"):
            continue

        wanted = str((step.get("with") or {}).get("python-version", ""))
        if not wanted.replace(".", "").isdigit():
            continue  # no version, a range, a matrix value...

        code = "import platform; print(platform.python_version())"
        result = subprocess.run(
            ["python", "-c", code],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
        current = result.stdout.strip()
        if result.returncode != 0 or not f"{current}.".startswith(
            f"{wanted}."
        ):
            raise ReplayError(
                f"{where}: the generated workflow sets up Python {wanted} "
                f"but `python` is {current or 'not usable'}; provide the "
                "same version (actions/setup-python in the template CI)"
            )
        log(f"{where}: `python` is {current}, as requested ({wanted})")


def run_step(
    title: str,
    step: dict[str, Any],
    defaults: dict[str, Any],
    env: dict[str, str],
    project: Path,
) -> int:
    for key in ("run", "shell", "working-directory"):
        check_supported(step.get(key, ""), title)

    shell = step.get("shell", defaults.get("shell"))
    if shell not in SHELLS:
        raise ReplayError(f"{title}: unsupported shell {shell!r}")

    cwd = project / step.get(
        "working-directory", defaults.get("working-directory", ".")
    )

    log(f"::group::{title}" if IN_GITHUB_ACTIONS else f"\n=== {title}")
    log("\n".join(f"  $ {line}" for line in step["run"].splitlines()))

    # like GitHub, the commands are written to a script file
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "step.sh"
        script.write_text(step["run"], encoding="utf-8")
        returncode = subprocess.run(
            [*SHELLS[shell], str(script)],
            cwd=cwd,
            env={**os.environ, **env, **literal_env(step.get("env"), title)},
            check=False,
        ).returncode

    if IN_GITHUB_ACTIONS:
        log("::endgroup::")
    return returncode


def replay(project: Path) -> int:
    """Run every `run:` step, return the number of steps executed."""
    workflows = sorted((project / ".github" / "workflows").glob("*.y*ml"))
    if not workflows:
        raise ReplayError(f"no workflow found in {project}/.github/workflows")

    executed = 0
    for path in workflows:
        workflow = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        workflow_name = f"{workflow.get('name', path.stem)} ({path.name})"
        workflow_env = literal_env(workflow.get("env"), workflow_name)

        for job_id, job in (workflow.get("jobs") or {}).items():
            job_name = f"{workflow_name} / {job.get('name', job_id)}"
            for key in ("if", "strategy"):
                if key in job:
                    raise ReplayError(f"{job_name}: `{key}:` is not supported")

            env = {**workflow_env, **literal_env(job.get("env"), job_name)}
            defaults = {**default_run(workflow), **default_run(job)}
            check_python_version(job, job_name, project)

            for index, step in enumerate(job.get("steps") or [], start=1):
                step_name = step.get("name") or step.get("uses") or "run"
                title = f"{job_name} / step {index}: {step_name}"

                if "run" not in step:
                    log(f"\n--- {title}: not a `run:` step, skipped")
                    continue
                if "if" in step:
                    raise ReplayError(f"{title}: `if:` is not supported")

                returncode = run_step(title, step, defaults, env, project)
                executed += 1

                if returncode != 0 and step.get("continue-on-error") is True:
                    log(f"{title}: exit code {returncode}, continue-on-error")
                elif returncode != 0:
                    raise ReplayError(
                        f"{title}: failed with exit code {returncode}, "
                        "remaining steps are not run"
                    )

    if executed == 0:
        raise ReplayError(
            "no `run:` step found in "
            + ", ".join(path.name for path in workflows)
        )
    return executed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "project", type=Path, help="directory of the generated project"
    )
    project = parser.parse_args().project.resolve()

    try:
        if not project.is_dir():
            raise ReplayError(f"{project} is not a directory")
        executed = replay(project)
    except ReplayError as error:
        log(f"::error::{error}" if IN_GITHUB_ACTIONS else f"\nERROR: {error}")
        return 1

    log(f"\nOK: {executed} `run:` step(s) of the generated CI succeeded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
