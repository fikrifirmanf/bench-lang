# bench/lang

A programming-language benchmark site that stays current on its own. Every compiler and runtime is pinned to an exact
Docker image. A daily bot opens a pull request when a newer stable release ships, CI reruns the benchmarks, and the
static site redeploys with the new numbers.

The benchmark programs come from
[hanabi1224/Programming-Language-Benchmarks](https://github.com/hanabi1224/Programming-Language-Benchmarks) (MIT),
pinned to a commit in `bench/upstream.json`. This project adds the runner, the automation and the website.

```
bench/            what to run: toolchains (image + version), machine profiles, the C timer
bench/programs/   this project's own implementations, plus expected outputs and data for its own problems
bench/problems.json  problems this project designed, merged with upstream's
bench/langs/      language configs for languages upstream has none for (upstream's YAML format)
runner/           Python CLI: build, measure, merge, version checks
data/             published results, read by the website at build time
web/              Next.js static site (neo-brutal design)
deploy/vm/        setup script for the 2 vCPU / 2 GB benchmark VM
.github/workflows ci, daily version bot, benchmark pipeline
```

## How a measurement works

1. `runner build` copies each upstream implementation into `.work/builds/<toolchain>/`, starts the toolchain's pinned
   image once, and compiles every program inside it. Each program must then reproduce upstream's expected output.
2. `runner measure` starts the same image with a CPU set and a hard memory cap (memory and swap are equal, so the
   container can never swap). A static C program, `bench/timer/timer.c`, is mounted into the container and runs each
   benchmark. It records wall time, user and system CPU time, and peak RSS from `wait4`, so `docker exec` startup is
   never counted.
3. Each input gets warmup runs, then N measured runs (mean and standard deviation). Timeouts, OOM kills, crashes and
   wrong output are recorded as statuses instead of numbers.
4. Before measuring, each job runs `timer --calibrate`: a fixed workload, timed seven times, fastest kept. The job's
   CPU model and that time are stored on every result row. CI runs each toolchain in its own job, and GitHub's
   runners do not all have the same CPU (both AMD EPYC 7763 and 9V45 have shown up), so a run can mix hardware.
   `runner hosts` lists the CPU and calibration of each job, warns when a toolchain ran on another CPU model or
   calibrated more than 15% away from the others, and the publish step adds that table to the workflow summary.
   The site shows a CPU column wherever a table mixes CPU models.
5. `runner merge` writes a dated run to `data/runs/<profile>/` and folds it into `data/latest/<profile>.json`. Only the
   (language, compiler) pairs that were re-measured are replaced, so a run that only updated Rust leaves every other
   language as it was.

Upstream tunes for x86 (`-march=broadwell`). On an ARM machine, such as an Apple Silicon Mac, the runner swaps those
flags for portable ones so you can test locally. Programs written with x86 intrinsics will not build there, which is
expected.

## Machine profiles (`bench/profiles.json`)

| profile    | where                         | CPUs (single / multi) | memory cap | repeats | inputs  |
|------------|-------------------------------|-----------------------|------------|---------|---------|
| `ci-4vcpu` | CI machine with 4 vCPUs       | 0 / 0-3               | 12 GB      | 3       | largest |
| `local`    | an Apple M5 laptop            | 0 / 0-1               | 4 GB       | 3       | largest |
| `small-vm` | your VM, self-hosted runner   | 1 / 0-1               | 1.7 GB     | 5       | largest |

The site opens on the first profile in `bench/profiles.json` that has results; the leaderboard and problem pages
switch between the others.

Each run has a time limit: 600 seconds on `local` and CI, 60 on the small VM. A program whose warmup run already
takes more than 30 seconds is timed once instead of three times (`slow_s`), so pure Python, Ruby and Perl can
finish the heaviest problems without the whole run taking all night.

The small VM never compiles anything. CI builds the programs and uploads them, and the VM downloads and runs them one
toolchain at a time. Java with ZGC is excluded there because a single run needs more than 2 GB, and `JAVA_TOOL_OPTIONS`
caps the heap at 1 GB.

## Run it locally

Needs Docker, Python 3.11+ and Node 24 with pnpm.

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m runner list                                   # configured toolchains
.venv/bin/python -m runner build   --toolchain go --problems nbody
.venv/bin/python -m runner measure --toolchain go --profile local --problems nbody
.venv/bin/python -m runner compare --profile local                 # what moved against data/
.venv/bin/python -m runner versions                                # newest stable releases
.venv/bin/python -m pytest -q tests

cd web && pnpm install && pnpm dev                                 # http://localhost:3000
```

`runner check --toolchain go --timing` runs only the correctness checks of the last build and times the largest
input once, which is the quick loop for writing a new program.

`runner merge --profile local` publishes local results into `data/`. Until CI publishes, the site shows that profile.

## Programs this project adds

Upstream has no program for many (language, problem) pairs, and some of its programs no longer build or run.
`bench/programs/` fills those gaps. Full coverage is the goal, not a condition for shipping: a language is
published as soon as it builds and passes the problems it has programs for. The site lists the problems a
language has no program for yet, and the leaderboard ranks a language once it covers 55% of the problems.

- `bench/programs/<problem>/<file>` holds this project's programs. Names never reuse an upstream file name.
- `bench/programs/sources.json` lists, per upstream config file, the programs to **add** (this project's, or
  upstream files its YAML leaves out) and upstream programs to **drop** because they fail on every machine.
- `bench/programs/include/<lang>/` is copied over upstream's project skeleton: GMP and PCRE2 for C and C++, extra
  Nimble packages, zarith and re for OCaml, a shared `MD5.swift`, and a Zig build that links PCRE2 on demand.

Every added program reproduces upstream's expected output, including the MD5 of Python's exact `json.dumps`
text in json-serde. File names follow upstream's flags: `-ffi` marks a native library (Zig's regex-redux calls
PCRE2 through C). Where a program replaces a broken upstream one, a comment at its top says what was wrong.

## Adding a problem

Problems this project designs go in `bench/problems.json`, next to upstream's `bench.yaml` (a name in both is an
error). Each entry has upstream's fields (`unittests`, `tests`, `data`) plus `category` (`cpu`, `memory`,
`concurrency`, `big-numbers` or `text`), a one-line `summary` and `measures`, which says what the problem tests that
the others do not. Expected outputs and data files go in `bench/programs/<problem>/`, beside the programs. Add the
same name and category to `PROBLEMS` in `web/src/lib/catalog.ts`; a test fails when the two disagree.

## Adding a language

Add one entry to `bench/toolchains.json`:

```json
{
  "id": "go",
  "lang": "go",
  "config": "bench_go.yaml",
  "compiler": "go",
  "version": "1.24.5",
  "image": "golang:{version}-bookworm",
  "version_command": "go version",
  "check": { "source": "dockerhub", "repo": "library/golang", "name_hint": "bookworm", "tag_regex": "^(\\d+\\.\\d+\\.\\d+)-bookworm$" }
}
```

- `config` and `compiler` select the language's YAML file and its environment. Build and run commands come from there.
  The runner reads `bench/langs/<config>` when it exists, and upstream's file of that name otherwise, so a
  language upstream does not have gets its YAML file in `bench/langs/`.
- `build`, `run_cmd`, `env`, `setup` (per program) and `image_setup` (once per container) override or extend upstream.
- `check` tells the version bot where to look: `dockerhub`, `mcr` or `github-tags`. Make `tag_regex` match stable
  releases only. For example, the .NET entry matches `10.0.402` but not the `11.0` tag, which currently points at a
  release candidate. OCaml reads the compiler's GitHub tags because `ocaml/opam` publishes images for the next,
  unreleased minor. `kotlin-jvm` stays on JDK 21: upstream's Gradle 8.13 wrapper cannot run on newer JDKs, so widen
  its regex once that wrapper is upgraded. `zig` stays on 0.14.x for the same kind of reason: upstream's `build.zig`
uses the 0.14 build API, which 0.15 removed.

## Deploy

1. Push this folder to a GitHub repository.
2. **Website:** import the repository in Vercel with Root Directory `web`. The site is a static export, so every push
   that changes `data/` redeploys it.
3. **Version bot:** create a fine-grained token with *Contents* and *Pull requests* write access to the repository,
   and save it as the secret `BOT_TOKEN`. Pull requests opened with the default token do not trigger other workflows,
   so without it the benchmarks would not rerun on the bot's pull requests.
4. **Small VM (optional):** on an x86_64 Ubuntu VM, run
   `sudo REPO_URL=https://github.com/<you>/<repo> RUNNER_TOKEN=<token> deploy/vm/setup.sh`, then set the repository
   variable `SMALL_VM_ENABLED=true`.
5. The **bench** workflow also runs every Sunday at 02:00 UTC (`schedule` in `.github/workflows/bench.yml`) and
   re-measures all toolchains. Edit the `cron` line to change it.
6. Run the **bench** workflow manually once with `all` to replace the imported numbers with your own.

### CircleCI as the fallback

GitHub Actions runs the benchmarks. `.circleci/config.yml` does the same jobs (without the small-VM leg) and runs
only when the **bench** workflow's plan, bench or publish job fails: a final `fallback` job calls CircleCI's API
with `fallback=true`. A plain push to CircleCI does nothing, so credits are not spent while Actions works. When one
toolchain fails, Actions still publishes the others, and CircleCI then re-measures everything the push planned.

1. Sign in at circleci.com with GitHub, set up this repository and pick the existing `.circleci/config.yml`.
2. Project Settings → Environment Variables: add `GH_BOT_TOKEN`, the fine-grained token from step 3 above. It pushes
   results to `main` and the version bot's branch. Those commits are authored as the token's owner (their GitHub
   no-reply address), because Vercel's Hobby plan deploys a private repository only for commits by its owner.
3. In GitHub, add the repository secret `CIRCLECI_TOKEN` (a CircleCI personal API token). Without it the fallback
   job only prints a warning. If the project slug is not `gh/<owner>/<repo>` (GitHub App projects use
   `circleci/<org-id>/<project-id>`), set the repository variable `CIRCLECI_PROJECT_SLUG`.
4. Optional: a daily schedule in Project Settings → Triggers with `run_versions` = `true` also works, but the
   GitHub **toolchain versions** workflow already does that.
5. To run it by hand, trigger a pipeline on `main` with `bench_toolchains` = `all` (or a list of ids).

The benchmark job uses the `large` machine class (4 vCPU, 15 GB), about 20 credits per minute, split over 8 parallel
machines. The free plan stops any job after one hour, so `bench.sh` balances the toolchains across machines using
how long each took on the M5 (`.circleci/weights.json`); update those numbers when a toolchain gets much slower. A
full run is roughly 200–300 machine minutes; a version bump is 10–30. The fallback re-measures the
toolchains whose entry in `bench/toolchains.json` changed and those whose programs under `bench/programs/` changed.

## Data

The site publishes two profiles: `ci-4vcpu`, which the bench workflow keeps current and the site opens on, and `local`, from
runs on an Apple M5 laptop. The earlier import of upstream's results was removed; `runner import-site` can still
bring upstream's numbers back.

`runner merge` also copies the source of every program with a published result into `data/sources/` (or run
`runner sources` on its own), because the site is built without upstream's checkout. Problem pages show that code
on request, highlighted at build time. It also copies upstream's LICENSE, which the `/licenses/` page shows: MIT
requires that notice wherever upstream's code is published.

There is no database. Every run stays in `data/runs/<profile>/` and git keeps the full record. At build time the site
replays those runs in order (the same fold as `runner merge`) to draw the "Over time" charts on language and problem
pages; they appear once a profile has two runs.

## Status

| part | state |
|------|-------|
| Runner, timer, statuses (timeout, OOM, wrong output) | tested locally with Docker |
| Toolchains verified end to end here | all 22, on an Apple M5 (ARM); every language passes all 18 upstream problems |
| x86-only programs | upstream's SIMD-intrinsics variants build only on x86; each language also has a portable program |
| Version checker | tested against live Docker Hub, MCR and GitHub |
| Website | type-checked, linted, static build of 53 pages, checked at desktop and 390px widths |
| Workflows | pass actionlint and shellcheck; they first run once pushed to GitHub |
| VM setup script | passes shellcheck; not yet run on a real VM |
