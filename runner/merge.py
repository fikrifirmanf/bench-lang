"""Fold per-toolchain results into a dated run and refresh the site's data files.

`data/latest/<profile>.json` keeps the newest result for every (language, compiler):
a run that only re-measured Rust replaces Rust rows and leaves every other language as it was.
"""

from __future__ import annotations

import logging
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from .config import DATA_DIR, load_profiles, write_json
from .models import DataIndex, Machine, ProfileSummary, ResultRow, Run, RunIndexEntry

log = logging.getLogger(__name__)

# Calibration times further apart than this mean two jobs ran on clearly different hardware.
CALIB_TOLERANCE = 0.15


def _read_run(path: Path) -> Run:
    return Run.model_validate_json(path.read_text())


def combine(parts: list[Run], run_id: str) -> Run:
    if not parts:
        raise ValueError("no results to merge")
    first = min(parts, key=lambda r: r.started_at)
    for warning in host_warnings(parts):
        log.warning("%s", warning)
    return Run(
        id=run_id,
        profile=first.profile,
        source=first.source,
        started_at=first.started_at,
        upstream_commit=first.upstream_commit,
        machine=typical_machine(parts),
        rows=[row for part in parts for row in part.rows],
    )


def typical_machine(parts: list[Run]) -> Machine:
    """The machine most toolchains in the run were measured on (ties go to the earliest job)."""
    counts = Counter(part.machine.cpu for part in parts)
    ordered = sorted(parts, key=lambda r: r.started_at)
    top = max(counts.values())
    return next(part.machine for part in ordered if counts[part.machine.cpu] == top)


def host_warnings(parts: list[Run]) -> list[str]:
    """One line per problem: toolchains measured on another CPU model, or on hardware that timed differently."""
    if len(parts) < 2:
        return []
    typical = typical_machine(parts)
    warnings = [
        f"{part.id} ran on {part.machine.cpu}, most toolchains ran on {typical.cpu}"
        for part in sorted(parts, key=lambda r: r.id)
        if part.machine.cpu != typical.cpu
    ]
    same_cpu = [p for p in parts if p.machine.cpu == typical.cpu and p.machine.calib_ms]
    if typical.calib_ms and same_cpu:
        reference = sorted(p.machine.calib_ms for p in same_cpu if p.machine.calib_ms)[len(same_cpu) // 2]
        for part in sorted(same_cpu, key=lambda r: r.id):
            assert part.machine.calib_ms is not None
            drift = part.machine.calib_ms / reference - 1
            if abs(drift) > CALIB_TOLERANCE:
                warnings.append(f"{part.id} calibrated {drift:+.0%} against the run's median on {typical.cpu}")
    return warnings


def fold_latest(previous: Run | None, fresh: Run) -> Run:
    replaced = {(r.lang, r.compiler) for r in fresh.rows}
    kept: list[ResultRow] = [] if previous is None else [r for r in previous.rows if (r.lang, r.compiler) not in replaced]
    return fresh.model_copy(update={"id": "latest", "rows": sorted([*kept, *fresh.rows], key=_row_key)})


def _row_key(row: ResultRow) -> tuple[str, int, str, str, str]:
    return (row.problem, row.input_index, row.lang, row.compiler, row.code)


def publish(run: Run) -> None:
    runs_dir = DATA_DIR / "runs" / run.profile
    write_json(runs_dir / f"{run.id}.json", run.model_dump())
    latest_path = DATA_DIR / "latest" / f"{run.profile}.json"
    previous = _read_run(latest_path) if latest_path.is_file() else None
    write_json(latest_path, fold_latest(previous, run).model_dump())
    rebuild_index()


def rebuild_index() -> DataIndex:
    entries: list[RunIndexEntry] = []
    for path in sorted((DATA_DIR / "runs").glob("*/*.json")):
        run = _read_run(path)
        entries.append(
            RunIndexEntry(id=run.id, profile=run.profile, started_at=run.started_at, source=run.source, rows=len(run.rows))
        )
    entries.sort(key=lambda e: e.started_at, reverse=True)
    summaries = [
        ProfileSummary(
            id=p.id,
            name=p.name,
            latest_run=next((e.id for e in entries if e.profile == p.id), None),
        )
        for p in load_profiles()
    ]
    index = DataIndex(profiles=summaries, runs=entries)
    write_json(DATA_DIR / "index.json", index.model_dump())
    return index


def read_parts(results: Path) -> list[Run]:
    return [_read_run(p) for p in sorted(results.glob("*.json"))]


def merge_results(results: Path, run_id: str | None = None) -> Run:
    parts = read_parts(results)
    stamp = run_id or datetime.now(UTC).strftime("%Y-%m-%d-%H%M")
    run = combine(parts, stamp)
    publish(run)
    return run
