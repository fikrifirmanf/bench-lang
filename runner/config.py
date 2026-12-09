"""Locations and loaders for the project's config files."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

from .models import (
    BenchFile,
    Environment,
    LangFile,
    LangProblem,
    OwnProblem,
    OwnProblemFile,
    Profile,
    ProfileFile,
    SourceChanges,
    Toolchain,
    ToolchainFile,
    Upstream,
)

ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = ROOT / "bench"
DATA_DIR = ROOT / "data"
WORK_DIR = ROOT / ".work"
UPSTREAM_DIR = ROOT / "vendor" / "upstream"
UPSTREAM_BENCH = UPSTREAM_DIR / "bench"
TOOLCHAINS_FILE = BENCH_DIR / "toolchains.json"
# This project's own implementations for problems upstream has no program for, laid out like upstream's tree.
PROGRAMS_DIR = BENCH_DIR / "programs"
# Problems this project designed, merged with upstream's bench.yaml.
OWN_PROBLEMS_FILE = BENCH_DIR / "problems.json"
# Language configs (upstream's bench_<lang>.yaml format) for languages upstream has none for, or replacing upstream's.
LANGS_DIR = BENCH_DIR / "langs"


class ConfigError(Exception):
    pass


def load_toolchains() -> list[Toolchain]:
    return ToolchainFile.model_validate_json(TOOLCHAINS_FILE.read_text()).toolchains


def get_toolchain(toolchain_id: str) -> Toolchain:
    found = next((t for t in load_toolchains() if t.id == toolchain_id), None)
    if found is None:
        raise ConfigError(f"unknown toolchain '{toolchain_id}'")
    return found


def load_profiles() -> list[Profile]:
    return ProfileFile.model_validate_json((BENCH_DIR / "profiles.json").read_text()).profiles


def get_profile(profile_id: str) -> Profile:
    found = next((p for p in load_profiles() if p.id == profile_id), None)
    if found is None:
        raise ConfigError(f"unknown profile '{profile_id}'")
    return found


def load_upstream() -> Upstream:
    return Upstream.model_validate_json((BENCH_DIR / "upstream.json").read_text())


def _upstream_yaml(name: str) -> object:
    path = UPSTREAM_BENCH / name
    if not path.is_file():
        raise ConfigError(f"{path} not found; run `python -m runner sync-upstream` first")
    return yaml.safe_load(path.read_text())


def load_own_problems() -> list[OwnProblem]:
    if not OWN_PROBLEMS_FILE.is_file():
        return []
    return OwnProblemFile.model_validate_json(OWN_PROBLEMS_FILE.read_text()).problems


def load_bench_file() -> BenchFile:
    """Upstream's problems followed by this project's; a name in both is an error, not an override."""
    upstream = BenchFile.model_validate(_upstream_yaml("bench.yaml"))
    own = load_own_problems()
    clash = {p.name for p in upstream.problems} & {p.name for p in own}
    if clash:
        raise ConfigError(f"bench/problems.json reuses upstream problem names: {', '.join(sorted(clash))}")
    return BenchFile(problems=[*upstream.problems, *own])


def problem_file(problem: str, name: str) -> Path:
    """An expected output or data file: bench/programs/<problem>/ first, then upstream's algorithm tree."""
    for base in (PROGRAMS_DIR, UPSTREAM_BENCH / "algorithm"):
        path = (base / problem / name).resolve()
        if not path.is_relative_to(base.resolve()):
            raise ConfigError(f"{problem}/{name} escapes {base}")
        if path.is_file():
            return path
    raise ConfigError(f"no file {name} for problem {problem} in bench/programs/ or upstream")


def generated_input(problem: OwnProblem, name: str) -> Path:
    """The input file `name` for a problem with a generator, created on first use and cached under .work/inputs/."""
    assert problem.generator is not None
    script = problem_file(problem.name, problem.generator)
    if "/" in name or name.startswith("."):
        raise ConfigError(f"generated input name must be a plain file name: {name!r}")
    target = WORK_DIR / "inputs" / problem.name / name
    if target.is_file() and target.stat().st_mtime >= script.stat().st_mtime:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    # -I: the script runs isolated from the environment and the current directory.
    subprocess.run([sys.executable, "-I", str(script), name, str(partial)], check=True, timeout=1800)
    partial.replace(target)
    return target


def lang_config_path(config: str) -> Path:
    """bench/langs/<config> when this project has one, otherwise upstream's file of that name."""
    own = LANGS_DIR / config
    return own if own.is_file() else UPSTREAM_BENCH / config


def load_source_changes() -> SourceChanges:
    return SourceChanges.model_validate_json((PROGRAMS_DIR / "sources.json").read_text())


def load_lang_file(toolchain: Toolchain) -> LangFile:
    """The language's problem list (bench/langs/ or upstream), changed as bench/programs/sources.json says."""
    path = lang_config_path(toolchain.config)
    if not path.is_file():
        raise ConfigError(f"{toolchain.config} is in neither bench/langs/ nor upstream; run `python -m runner sync-upstream`")
    lang_file = LangFile.model_validate(yaml.safe_load(path.read_text()))
    changes = load_source_changes()
    problems = {p.name: list(p.source) for p in lang_file.problems}
    for name, sources in changes.add.get(toolchain.config, {}).items():
        listed = problems.setdefault(name, [])
        listed += [s for s in sources if s not in listed]
    for name, sources in changes.drop.get(toolchain.config, {}).items():
        problems[name] = [s for s in problems.get(name, []) if s not in sources]
    return lang_file.model_copy(update={"problems": [LangProblem(name=n, source=s) for n, s in problems.items()]})


def source_path(problem: str, name: str) -> Path:
    """A program from bench/programs/ if this project wrote one, otherwise upstream's file."""
    own = PROGRAMS_DIR / problem / name
    return own if own.is_file() else UPSTREAM_BENCH / "algorithm" / problem / name


def include_dirs(include: str) -> list[Path]:
    """Upstream's project skeleton for a language, then this project's additions to it (copied on top)."""
    return [d for d in (UPSTREAM_BENCH / "include" / include, PROGRAMS_DIR / "include" / include) if d.is_dir()]


def select_environment(lang_file: LangFile, toolchain: Toolchain) -> Environment:
    found = next((e for e in lang_file.environments if e.compiler == toolchain.compiler and e.enabled), None)
    if found is None:
        raise ConfigError(f"{toolchain.config} has no enabled environment for compiler '{toolchain.compiler}'")
    return found


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)
