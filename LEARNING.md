# Learning log

## Phase 0: Workstation setup
- Installed WSL2 with Ubuntu 24.04. Everything for this project runs inside Ubuntu, not Windows.
- Docker gave "permission denied" on /var/run/docker.sock inside Ubuntu. Fixed by turning on
  WSL integration in Docker Desktop and restarting WSL (`wsl --shutdown`).
- `gh auth login` kept failing with "slow_down". Ubuntu's built-in gh was too old;
  installing the current version from GitHub's apt repo fixed it.
- Lesson: `PS C:\>` is PowerShell, `user@host:~$` is Ubuntu. Check which terminal you're in.

## Phase 1: The app
- Ran taskapi locally and tested it with curl.
- /healthz = liveness (process is alive). /readyz = readiness (database answers, can take traffic).
- /metrics exposes request counts and durations for Prometheus.

## Phase 2: Git workflow
- Protected main with a ruleset: direct pushes are rejected, every change needs a pull request.
- Created a merge conflict on purpose and resolved it by removing the <<<<<<< ======= >>>>>>> markers.

## Phase 3: Docker
- Built a multi-stage, non-root image and ran it with PostgreSQL using Docker Compose.
- Got confusing results because an old uvicorn was still running on port 8000 and answering
  instead of the container. Found it with `pgrep -af uvicorn`. Lesson: check what's really answering.
- Stopping the database made /readyz return 503 while /healthz stayed 200.

## Phase 4: CI with GitHub Actions
- Pipeline lints, tests, builds, smoke-tests and scans the image, and pushes to ghcr.io on merge.
- Trivy blocked the first build: 14 HIGH CVEs. 9 came from outdated Debian packages in the base
  image, 5 from libraries bundled inside pip. Fixed by running `apt-get upgrade` in the Dockerfile
  and removing pip from the runtime image. Lesson: fix the cause, don't turn off the scanner.
- Made test and build required checks. A PR with a broken test can't be merged.
