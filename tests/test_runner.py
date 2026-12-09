from runner.importsite import parse_mb, parse_ms, parse_page
from runner.merge import combine, fold_latest, host_warnings
from runner.models import BenchInput, LangProblem, Machine, ProblemSpec, ResultRow, Run, VersionCheck
from runner.stats import Sample, outputs_match, parse_flags, split_compiler, summarize
from runner.versions import newest


def test_parse_flags_reads_upstream_suffixes() -> None:
    assert parse_flags("1.rs") == []
    assert parse_flags("4-i.rs") == ["intrinsics"]
    assert parse_flags("2-m.go") == ["multi-thread"]
    assert parse_flags("6-im.cpp") == ["intrinsics", "multi-thread"]
    assert parse_flags("1-mffi.c") == ["ffi", "multi-thread"]
    assert parse_flags("0-ffi.go") == ["ffi"]
    assert parse_flags("1-http2.go") == []
    assert parse_flags("0-unsafe.rs") == []


def test_split_compiler_drops_distro_suffix() -> None:
    assert split_compiler("rustc 1.88.0") == ("rustc", "1.88.0")
    assert split_compiler("clang++ 14.0.0-1ubuntu1.1") == ("clang++", "14.0.0")
    assert split_compiler("rustc 1.90.0-nightly") == ("rustc", "1.90.0-nightly")
    assert split_compiler("openjdk/zgc 21") == ("openjdk/zgc", "21")


def test_summarize_uses_mean_and_peak() -> None:
    summary = summarize([Sample(100, 90, 5, 2048), Sample(110, 95, 5, 4096)])
    assert summary.time_ms == 105
    assert summary.stddev_ms == 5
    assert summary.peak_mem_mb == 4.0


def test_outputs_match_ignores_trailing_whitespace() -> None:
    assert outputs_match("a  \nb\n\n", "a\nb")
    assert not outputs_match("a\nc", "a\nb")


def test_newest_picks_highest_stable_tag() -> None:
    check = VersionCheck(source="dockerhub", repo="library/x", tag_regex=r"^(\d+\.\d+\.\d+)-slim$")
    tags = ["1.9.0-slim", "1.10.2-slim", "1.11.0rc1-slim", "latest", "1.10.2"]
    assert newest(check, tags) == "1.10.2"
    assert newest(check, ["latest"]) is None


def test_lang_problem_accepts_empty_source() -> None:
    assert LangProblem.model_validate({"name": "nbody", "source": None}).source == []


def _row(lang: str, compiler: str, time_ms: float) -> ResultRow:
    return ResultRow(
        problem="nbody", input="500", input_index=0, lang=lang, compiler=compiler, version="1", code="1.x",
        flags=[], status="ok", time_ms=time_ms, measured_at="2026-01-01",
    )


def _run(rows: list[ResultRow]) -> Run:
    machine = Machine(profile="ci-4vcpu", cpu="cpu", cores=4, memory_mb=1, os="linux", arch="amd64")
    return Run(id="r", profile="ci-4vcpu", source="runner", started_at="2026-01-01T00:00:00+00:00",
               upstream_commit=None, machine=machine, rows=rows)


def test_fold_latest_replaces_only_remeasured_compilers() -> None:
    previous = _run([_row("rust", "rustc", 200), _row("go", "go", 300)])
    fresh = _run([_row("rust", "rustc", 150)])
    latest = fold_latest(previous, fresh)
    times = {(r.lang, r.time_ms) for r in latest.rows}
    assert times == {("rust", 150), ("go", 300)}
    assert latest.id == "latest"


PAGE = """
<p>Input: 500000</p>
<table><tr><th>lang</th></tr><tbody>
<tr><td><a href="/rust">rust</a></td><td><a>1.rs</a></td><td> 163ms </td><td>0.3ms</td><td>1.8MB</td>
<td>157ms</td><td>0ms</td><td title="g++ x > y">rustc 1.88.0</td></tr>
<tr><td>ruby</td><td>1.rb</td><td>timeout</td><td>0.0ms</td><td>13.5MB</td><td>4980ms</td><td>0ms</td><td>ruby 3.4.5</td></tr>
</tbody></table>
"""


def test_parse_page_reads_tables_and_timeouts() -> None:
    spec = ProblemSpec(name="nbody", tests=[BenchInput(input="500000"), BenchInput(input="5000000")])
    rows = parse_page(PAGE, spec, "2025-08-01")
    assert [(r.lang, r.status, r.time_ms, r.compiler) for r in rows] == [
        ("rust", "ok", 163.0, "rustc"),
        ("ruby", "timeout", None, "ruby"),
    ]
    assert rows[0].peak_mem_mb == 1.8
    assert rows[0].input_index == 0


def test_units() -> None:
    assert parse_ms("1.5s") == 1500
    assert parse_ms("timeout") is None
    assert parse_mb("2.0GB") == 2048


def _job(toolchain: str, cpu: str, calib_ms: float | None, started: str = "2026-01-01T00:00:00+00:00") -> Run:
    machine = Machine(profile="ci-4vcpu", cpu=cpu, cores=4, memory_mb=1, os="linux", arch="amd64", calib_ms=calib_ms)
    row = _row(toolchain, toolchain, 100).model_copy(update={"cpu": cpu, "calib_ms": calib_ms})
    return Run(id=toolchain, profile="ci-4vcpu", source="runner", started_at=started,
               upstream_commit=None, machine=machine, rows=[row])


def test_combine_keeps_each_rows_cpu_and_reports_the_common_one() -> None:
    # The earliest job ran on the odd CPU; the run must still describe the CPU most jobs used.
    parts = [
        _job("go", "EPYC 9V45", 300, started="2026-01-01T00:00:00+00:00"),
        _job("rust", "EPYC 7763", 410, started="2026-01-01T00:01:00+00:00"),
        _job("zig", "EPYC 7763", 405, started="2026-01-01T00:02:00+00:00"),
    ]
    run = combine(parts, "2026-01-01-0000")
    assert run.machine.cpu == "EPYC 7763"
    assert {(r.lang, r.cpu) for r in run.rows} == {("go", "EPYC 9V45"), ("rust", "EPYC 7763"), ("zig", "EPYC 7763")}


def test_host_warnings_flags_other_cpus_and_calibration_drift() -> None:
    parts = [
        _job("go", "EPYC 9V45", 300),
        _job("rust", "EPYC 7763", 400),
        _job("zig", "EPYC 7763", 402),
        _job("nim", "EPYC 7763", 520),
    ]
    warnings = host_warnings(parts)
    assert len(warnings) == 2
    assert warnings[0].startswith("go ran on EPYC 9V45")
    assert warnings[1].startswith("nim calibrated +")


def test_host_warnings_silent_when_every_job_matches() -> None:
    assert host_warnings([_job("go", "EPYC 7763", 400), _job("rust", "EPYC 7763", 404)]) == []


def test_rows_recorded_before_cpu_tracking_still_load() -> None:
    old = {"problem": "nbody", "input": "5", "input_index": 0, "lang": "go", "compiler": "go", "version": "1",
           "code": "1.go", "flags": [], "status": "ok", "time_ms": 1.0, "measured_at": "2026-01-01"}
    assert ResultRow.model_validate(old).cpu is None


# This project's own problems and language configs.

import json as _json
from pathlib import Path

import pytest

from runner import config as cfg
from runner.models import Toolchain


def _own_tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, problems: list[dict]) -> None:
    upstream = tmp_path / "upstream"
    (upstream / "algorithm" / "nbody").mkdir(parents=True)
    (upstream / "algorithm" / "nbody" / "1000_out").write_text("upstream nbody\n")
    (upstream / "bench.yaml").write_text("problems:\n  - name: nbody\n    unittests:\n      - input: 1000\n        output: 1000_out\n")
    (upstream / "bench_c.yaml").write_text(
        "lang: c\nsource_rename_to: c.c\nproblems:\n  - name: nbody\n    source: [1.c]\n"
        "environments:\n  - compiler: gcc\n    build: make\n    out_dir: out\n    run_cmd: app\n"
    )
    programs = tmp_path / "programs"
    (programs / "bf-vm").mkdir(parents=True)
    (programs / "bf-vm" / "hello_out").write_text("Hello\n")
    (programs / "sources.json").write_text("{}")
    own = tmp_path / "problems.json"
    own.write_text(_json.dumps({"problems": problems}))
    monkeypatch.setattr(cfg, "UPSTREAM_BENCH", upstream)
    monkeypatch.setattr(cfg, "PROGRAMS_DIR", programs)
    monkeypatch.setattr(cfg, "OWN_PROBLEMS_FILE", own)
    monkeypatch.setattr(cfg, "LANGS_DIR", tmp_path / "langs")


BF = {"name": "bf-vm", "category": "cpu", "summary": "s", "measures": "m",
      "unittests": [{"input": "hello", "output": "hello_out"}], "tests": [{"input": "big"}]}


def test_own_problems_follow_upstream_and_read_their_own_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _own_tree(tmp_path, monkeypatch, [BF])
    assert [p.name for p in cfg.load_bench_file().problems] == ["nbody", "bf-vm"]
    assert cfg.problem_file("bf-vm", "hello_out").read_text() == "Hello\n"
    assert cfg.problem_file("nbody", "1000_out").read_text() == "upstream nbody\n"


def test_own_problem_may_not_reuse_an_upstream_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _own_tree(tmp_path, monkeypatch, [{**BF, "name": "nbody"}])
    with pytest.raises(cfg.ConfigError, match="nbody"):
        cfg.load_bench_file()


def test_problem_file_rejects_paths_outside_the_problem_trees(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _own_tree(tmp_path, monkeypatch, [BF])
    (tmp_path / "secret").write_text("x")
    with pytest.raises(cfg.ConfigError, match="escapes"):
        cfg.problem_file("bf-vm", "../../secret")


def test_lang_config_in_bench_langs_replaces_upstreams(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _own_tree(tmp_path, monkeypatch, [BF])
    toolchain = Toolchain(id="c-gcc", lang="c", config="bench_c.yaml", compiler="gcc", version="1", image="gcc")
    assert [p.name for p in cfg.load_lang_file(toolchain).problems] == ["nbody"]
    (tmp_path / "langs").mkdir()
    (tmp_path / "langs" / "bench_c.yaml").write_text(
        "lang: c\nsource_rename_to: c.c\nproblems:\n  - name: bf-vm\n    source: [1.c]\n"
        "environments:\n  - compiler: gcc\n    build: make\n    out_dir: out\n    run_cmd: app\n"
    )
    assert [p.name for p in cfg.load_lang_file(toolchain).problems] == ["bf-vm"]


def test_lang_config_missing_everywhere_is_a_config_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _own_tree(tmp_path, monkeypatch, [BF])
    toolchain = Toolchain(id="gleam", lang="gleam", config="bench_gleam.yaml", compiler="gleam", version="1", image="x")
    with pytest.raises(cfg.ConfigError, match="bench_gleam.yaml"):
        cfg.load_lang_file(toolchain)


def test_planner_selects_toolchains_for_changed_langs_and_problem_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from runner import compare

    _own_tree(tmp_path, monkeypatch, [BF])
    (tmp_path / "langs").mkdir()
    (tmp_path / "langs" / "bench_gleam.yaml").write_text(
        "lang: gleam\nsource_rename_to: main.gleam\nproblems:\n  - name: nbody\n    source: []\n"
        "environments:\n  - compiler: gleam\n    build: gleam build\n    out_dir: out\n    run_cmd: app\n"
    )
    (tmp_path / "upstream" / "bench_c.yaml").write_text(
        "lang: c\nsource_rename_to: c.c\nproblems:\n  - name: bf-vm\n    source: [1.c]\n"
        "environments:\n  - compiler: gcc\n    build: make\n    out_dir: out\n    run_cmd: app\n"
    )
    toolchains = [
        Toolchain(id="c-gcc", lang="c", config="bench_c.yaml", compiler="gcc", version="1", image="gcc"),
        Toolchain(id="gleam", lang="gleam", config="bench_gleam.yaml", compiler="gleam", version="1", image="x"),
    ]
    monkeypatch.setattr(compare, "load_toolchains", lambda: toolchains)
    assert compare.program_toolchains(["bench/langs/bench_gleam.yaml"], None) == ["gleam"]
    assert compare.program_toolchains(["bench/programs/bf-vm/hello_out"], None) == ["c-gcc"]
    assert compare.program_toolchains(["bench/problems.json"], None) == ["c-gcc"]
    assert compare.program_toolchains(["README.md"], None) == []


def test_every_own_problem_has_a_matching_site_catalog_entry() -> None:
    """The site's catalog is bundled for the browser, so it repeats bench/problems.json's names and categories."""
    import re

    catalog = (cfg.ROOT / "web" / "src" / "lib" / "catalog.ts").read_text()
    entries = dict(re.findall(r'^\s+"?([a-z0-9-]+)"?: \{ summary: ".*?", category: "([a-z-]+)" \}', catalog, re.M))
    assert "nbody" in entries  # the pattern still matches the file's format
    for problem in cfg.load_own_problems():
        assert entries.get(problem.name) == problem.category, f"{problem.name} is missing from catalog.ts or differs"
