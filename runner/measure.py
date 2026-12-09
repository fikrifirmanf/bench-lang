"""Run built implementations under a machine profile and record their cost."""

from __future__ import annotations

import json
import logging
import shlex
import shutil
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from . import docker
from .build import builds_dir
from .config import WORK_DIR, generated_input, load_bench_file, problem_file, write_json
from .machine import describe
from .models import BuildEntry, BuildManifest, Machine, OwnProblem, Profile, ProblemSpec, ResultRow, Run, Status, Toolchain
from .stats import Sample, outputs_match, parse_flags, summarize
from .timer import ensure_timer
from .upstream import current_commit

log = logging.getLogger(__name__)

STDOUT_FILE = "_bench_stdout"


def results_dir(profile: Profile) -> Path:
    return WORK_DIR / "results" / profile.id


@dataclass(frozen=True)
class Attempt:
    status: Status
    sample: Sample | None


def _stage_data(spec: ProblemSpec, out: Path) -> None:
    if isinstance(spec, OwnProblem) and spec.generator:
        for name in dict.fromkeys([*(u.input for u in spec.unittests), *(t.input for t in spec.tests)]):
            target = out / name
            if not target.is_file():
                shutil.copyfile(generated_input(spec, name), target)
    for name in spec.data:
        source = problem_file(spec.name, name)
        if source.suffix == ".zip":
            with zipfile.ZipFile(source) as archive:
                archive.extractall(out)
        else:
            shutil.copyfile(source, out / source.name)


class Measurer:
    def __init__(self, box: docker.Container, profile: Profile) -> None:
        self.box = box
        self.profile = profile

    def once(self, argv: list[str], workdir: str, cpus: str) -> Attempt:
        timeout_ms = self.profile.timeout_s * 1000
        cmd = ["/opt/bench/timer", "--timeout-ms", str(timeout_ms), "--cpus", cpus, "--stdout", STDOUT_FILE, "--", *argv]
        result = self.box.exec(cmd, workdir=workdir, timeout_s=self.profile.timeout_s + 60)
        try:
            report = json.loads(result.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            log.warning("timer gave no report: %s", result.stderr.strip()[-200:])
            return Attempt("fail", None)
        if "error" in report:
            log.warning("timer error: %s", report["error"])
            return Attempt("fail", None)
        if report["timeout"]:
            return Attempt("timeout", None)
        if report["signal"] == 9:
            return Attempt("oom", None)
        if report["exit"] != 0:
            return Attempt("fail", None)
        sample = Sample(report["wall_ms"], report["user_ms"], report["sys_ms"], report["maxrss_kb"])
        return Attempt("ok", sample)


def _argv(run_cmd: str, out: Path, args: str) -> list[str]:
    argv = shlex.split(run_cmd)
    if (out / argv[0]).is_file():
        argv[0] = f"./{argv[0]}"
    return [*argv, *shlex.split(args)]


def _unit_tests(
    measurer: Measurer, entry: BuildEntry, spec: ProblemSpec, out: Path, workdir: str, cpus: str
) -> Status | None:
    """Runs upstream's small inputs and compares the output; returns the failure, or None when all pass."""
    for unit in spec.unittests:
        attempt = measurer.once(_argv(entry.run_cmd, out, unit.input), workdir, cpus)
        expected = problem_file(spec.name, unit.output).read_text()
        produced = (out / STDOUT_FILE).read_text(errors="replace") if (out / STDOUT_FILE).is_file() else ""
        if attempt.status != "ok" or not outputs_match(produced, expected):
            status: Status = attempt.status if attempt.status != "ok" else "wrong-output"
            log.info("%s %s failed check %s: %s", entry.problem, entry.source, unit.input, status)
            if status == "wrong-output":
                log.info("    expected %r\n    produced %r", expected[:160], produced[:160])
            return status
    return None


def calibrate(box: docker.Container, cpus: str) -> float | None:
    """Times the timer's fixed workload on `cpus`; None when the timer cannot report it."""
    result = box.exec(["/opt/bench/timer", "--calibrate", "--cpus", cpus], workdir="/", timeout_s=300)
    try:
        return float(json.loads(result.stdout.strip().splitlines()[-1])["calib_ms"])
    except (json.JSONDecodeError, IndexError, KeyError, ValueError):
        log.warning("calibration gave no report: %s", result.stderr.strip()[-200:])
        return None


def _measure_entry(
    measurer: Measurer, entry: BuildEntry, spec: ProblemSpec, root: Path, toolchain: Toolchain, machine: Machine
) -> list[ResultRow]:
    profile = measurer.profile
    out = root / entry.path / entry.out_dir
    workdir = f"/work/{entry.path}/{entry.out_dir}"
    flags = parse_flags(entry.source)
    cpus = profile.cpuset_multi if "multi-thread" in flags else profile.cpuset_single
    _stage_data(spec, out)

    indexed = list(enumerate(spec.tests))
    targets = indexed if profile.inputs == "all" else indexed[-1:]
    now = datetime.now(UTC).date().isoformat()

    def row(index: int, test_input: str, status: Status, sample_rows: list[Sample]) -> ResultRow:
        fields: dict[str, float] = {}
        if status == "ok":
            summary = summarize(sample_rows)
            fields = {
                "time_ms": summary.time_ms,
                "stddev_ms": summary.stddev_ms,
                "user_ms": summary.user_ms,
                "sys_ms": summary.sys_ms,
                "peak_mem_mb": summary.peak_mem_mb,
            }
        return ResultRow(
            problem=entry.problem,
            input=test_input,
            input_index=index,
            code=entry.source,
            flags=flags,
            status=status,
            measured_at=now,
            lang=toolchain.lang,
            compiler=toolchain.compiler,
            version=toolchain.version,
            cpu=machine.cpu,
            calib_ms=machine.calib_ms,
            **fields,
        )

    if entry.status != "ok":
        return [row(i, t.input, "build-fail", []) for i, t in targets]

    failed = _unit_tests(measurer, entry, spec, out, workdir, cpus)
    if failed is not None:
        return [row(i, t.input, failed, []) for i, t in targets]

    rows: list[ResultRow] = []
    for index, test in targets:
        argv = _argv(entry.run_cmd, out, test.input)
        repeats = profile.repeats
        final: Status = "ok"
        for _ in range(profile.warmup):
            warmup = measurer.once(argv, workdir, cpus)
            if warmup.status != "ok" or warmup.sample is None:
                final = warmup.status
                break
            # A run this long varies little between repeats, and repeating it would stretch the whole run.
            if profile.slow_s and warmup.sample.wall_ms > profile.slow_s * 1000:
                repeats = 1
        samples: list[Sample] = []
        for _ in range(repeats if final == "ok" else 0):
            attempt = measurer.once(argv, workdir, cpus)
            if attempt.status != "ok" or attempt.sample is None:
                final = attempt.status
                break
            samples.append(attempt.sample)
        rows.append(row(index, test.input, final, samples))
        log.info("%s %s input=%s -> %s", entry.problem, entry.source, test.input, rows[-1].time_ms or final)
    return rows


def _container(toolchain: Toolchain, profile: Profile, manifest: BuildManifest, root: Path) -> docker.Container:
    timer = ensure_timer()
    docker.pull(manifest.image)
    return docker.Container(
        image=manifest.image,
        name=f"bench-run-{toolchain.id}",
        mounts=[(root, "/work", False), (timer, "/opt/bench/timer", True)],
        env={**toolchain.env, **profile.env},
        cpuset=profile.cpuset_multi,
        memory_mb=profile.memory_mb,
    )


def _image_setup(box: docker.Container, toolchain: Toolchain) -> None:
    if toolchain.image_setup:
        setup = box.sh(" && ".join(toolchain.fill(s) for s in toolchain.image_setup), timeout_s=900)
        if setup.code != 0:
            raise docker.DockerError(f"image setup failed: {setup.stderr.strip()[-400:]}")


def check(
    toolchain: Toolchain, profile: Profile, problems: set[str] | None = None, timing: bool = False
) -> dict[str, str]:
    """Runs the correctness checks of the last build, keyed by problem/source. With `timing`, programs that pass
    also run the largest input once, so slow ones show up before a full measurement."""
    root = builds_dir(toolchain)
    manifest = BuildManifest.model_validate_json((root / "manifest.json").read_text())
    specs = {p.name: p for p in load_bench_file().problems}
    results: dict[str, str] = {}
    with _container(toolchain, profile, manifest, root) as box:
        _image_setup(box, toolchain)
        measurer = Measurer(box, profile)
        for entry in manifest.entries:
            if problems is not None and entry.problem not in problems:
                continue
            key = f"{entry.problem}/{entry.source}"
            if entry.status != "ok":
                results[key] = entry.status
                continue
            out = root / entry.path / entry.out_dir
            cpus = profile.cpuset_multi if "multi-thread" in parse_flags(entry.source) else profile.cpuset_single
            spec = specs[entry.problem]
            _stage_data(spec, out)
            workdir = f"/work/{entry.path}/{entry.out_dir}"
            failed = _unit_tests(measurer, entry, spec, out, workdir, cpus)
            results[key] = failed or "ok"
            if failed is None and timing and spec.tests:
                largest = spec.tests[-1].input
                attempt = measurer.once(_argv(entry.run_cmd, out, largest), workdir, cpus)
                took = f"{attempt.sample.wall_ms / 1000:.1f}s" if attempt.sample else attempt.status
                results[key] = f"ok ({largest}: {took})"
    return results


def measure(toolchain: Toolchain, profile: Profile, problems: set[str] | None = None) -> Run:
    if profile.id in toolchain.exclude_profiles:
        raise ValueError(f"{toolchain.id} is excluded from profile {profile.id}")
    root = builds_dir(toolchain)
    manifest = BuildManifest.model_validate_json((root / "manifest.json").read_text())
    specs = {p.name: p for p in load_bench_file().problems}
    started = datetime.now(UTC)
    rows: list[ResultRow] = []
    with _container(toolchain, profile, manifest, root) as box:
        _image_setup(box, toolchain)
        machine = describe(profile.id, manifest.arch).model_copy(
            update={"calib_ms": calibrate(box, profile.cpuset_single)}
        )
        log.info("measuring on %s (calibration %s ms)", machine.cpu, machine.calib_ms)
        measurer = Measurer(box, profile)
        selected = [e for e in manifest.entries if problems is None or e.problem in problems]
        for entry in selected:
            rows += _measure_entry(measurer, entry, specs[entry.problem], root, toolchain, machine)

    run = Run(
        id=toolchain.id,
        profile=profile.id,
        source="runner",
        started_at=started.isoformat(timespec="seconds"),
        upstream_commit=current_commit(),
        machine=machine,
        rows=rows,
    )
    write_json(results_dir(profile) / f"{toolchain.id}.json", run.model_dump())
    return run
