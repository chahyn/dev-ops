# Task List API

[![CI/CD](https://github.com/chahyn/dev-ops/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/chahyn/dev-ops/actions/workflows/ci-cd.yml)

A small REST API to create, list, view, update and delete tasks. The API is simple on purpose: the goal of the project is to take it through a complete DevOps workflow, with automated tests, CI/CD, Docker, observability, security scans and Kubernetes.

**Authors:** Chahine Ouledouhiba and Ayoub Tlili

**Contents**

- [How it works](#how-it-works)
- [Project structure](#project-structure)
- [Setup](#setup)
- [Run locally](#run-locally)
- [Run with Docker](#run-with-docker)
- [Deploy to Kubernetes](#deploy-to-kubernetes)
- [API examples](#api-examples)
- [CI/CD pipeline](#cicd-pipeline)
- [Observability](#observability)
- [Security](#security)
- [Limits](#limits)
- [Troubleshooting](#troubleshooting)
- [Report and presentation](#report-and-presentation)

## How it works

```mermaid
flowchart LR
    client([Client]) --> api[Task List API]
    prometheus[Prometheus] -- reads /metrics --> api
    grafana[Grafana] -- queries --> prometheus
    api -- sends traces --> jaeger[Jaeger]
    api -- writes --> logs[JSON logs]
```

The API is written in Python with FastAPI, which checks the input and generates the interactive documentation. Every request goes through one piece of code (a middleware) that counts it, times it and logs it, so the API endpoints contain no monitoring code.

There are three ways to run the project:

| Way | What it starts | Use it to | API address |
|---|---|---|---|
| [Locally](#run-locally) | The API only | Change the code and run the tests | http://localhost:8000 |
| [Docker Compose](#run-with-docker) | The API, Prometheus, Grafana and Jaeger | See the dashboard and the traces | http://localhost:8000 |
| [Kubernetes](#deploy-to-kubernetes) | The published image in a kind cluster | See the real deployment | http://localhost:8080 |

## Project structure

```text
app/
  main.py               API endpoints and input validation
  observability.py      Metrics, logs, tracing and security headers
tests/                  Automated tests
Dockerfile              How the API image is built
compose.yaml            API and monitoring tools for local use
observability/          Prometheus settings and Grafana dashboard
kind-config.yaml        Local Kubernetes cluster
k8s/
  deployment.yaml       How the API runs in Kubernetes
  service.yaml          How the API is reached from outside
.github/workflows/      CI/CD pipeline
docs/                   Final report and presentation
docs/evidence/          Screenshots, logs, metrics and scan results
```

## Setup

Install what you need for the way you want to run it:

| To do this | You need |
|---|---|
| Run the API and its tests | Python 3.13 |
| Run with Docker | Docker with Docker Compose |
| Deploy to Kubernetes | Docker, [kind](https://kind.sigs.k8s.io/) and kubectl |

Then get the code:

```bash
git clone https://github.com/chahyn/dev-ops.git
cd dev-ops
```

## Run locally

1. Create a virtual environment, so the dependencies stay separate from your other projects:

   ```bash
   python -m venv .venv
   ```

2. Activate it:

   | Terminal | Command |
   |---|---|
   | Windows PowerShell | `.venv\Scripts\Activate.ps1` |
   | Windows Git Bash | `source .venv/Scripts/activate` |
   | Linux or macOS | `source .venv/bin/activate` |

3. Install the dependencies and run the tests:

   ```bash
   pip install -r requirements-dev.txt
   python -m pytest
   ```

4. Start the API:

   ```bash
   uvicorn app.main:app --no-access-log
   ```

Open http://localhost:8000/docs to try every endpoint from your browser. Press `Ctrl+C` to stop the API.

The `--no-access-log` option turns off the server's own plain-text request logs, because the API already writes its own in JSON.

## Run with Docker

### Only the API

This downloads and runs the published image:

```bash
docker run --rm -p 8000:8000 ghcr.io/chahyn/dev-ops:latest
```

### The API with its monitoring tools

This builds the image from the code and starts everything:

```bash
docker compose up -d --build
```

| Service | Address | What it shows |
|---|---|---|
| API | http://localhost:8000/docs | The endpoints |
| Grafana | http://localhost:3000/d/task-api | The dashboard |
| Prometheus | http://localhost:9090 | The raw metrics |
| Jaeger | http://localhost:16686 | The traces |

The dashboard and traces stay empty until you send a few requests, for example the [API examples](#api-examples) below.

```bash
docker compose logs -f api      # follow the API logs
docker compose down             # stop everything
```

Grafana can be viewed without a login. This is for local use only, and all the ports are reachable only from your own machine.

## Deploy to Kubernetes

[kind](https://kind.sigs.k8s.io/) runs a small Kubernetes cluster inside Docker.

1. Create the cluster. The configuration connects port 8080 of your machine to the API:

   ```bash
   kind create cluster --config kind-config.yaml
   ```

2. Deploy the API. The cluster downloads the published image:

   ```bash
   kubectl apply -f k8s/
   ```

3. Wait until it is ready, then test it:

   ```bash
   kubectl rollout status deployment/task-api
   curl http://localhost:8080/health
   ```

What the manifests define:

- **Deployment:** runs one copy of the API. Kubernetes calls `/health` to know when the API is ready to receive traffic, and restarts it if it stops answering. CPU and memory are limited.
- **Service:** gives the API a fixed address, whichever pod is running.

Useful commands:

```bash
kubectl get pods,services                 # see what is running
kubectl logs deployment/task-api          # read the logs
kind delete cluster --name dev-ops        # remove the cluster
```

## API examples

| Method | Path | Action | Success |
|---|---|---|---|
| `GET` | `/tasks` | List all tasks | 200 |
| `POST` | `/tasks` | Create a task | 201 |
| `GET` | `/tasks/{id}` | View one task | 200 |
| `PUT` | `/tasks/{id}` | Update a task | 200 |
| `DELETE` | `/tasks/{id}` | Delete a task | 204 |
| `GET` | `/health` | Check that the API is running | 200 |
| `GET` | `/metrics` | Read the Prometheus metrics | 200 |

A task has three fields:

| Field | Type | Notes |
|---|---|---|
| `id` | Integer | Chosen by the API |
| `title` | Text | Required, 1 to 100 characters |
| `done` | True or false | `false` if you leave it out |

These examples are for Bash. On Windows, use Git Bash or the `/docs` page. With Kubernetes, replace port 8000 with 8080.

**Create a task**

```bash
curl -X POST http://localhost:8000/tasks -H "Content-Type: application/json" -d '{"title": "Write report"}'
```

```json
{"title": "Write report", "done": false, "id": 1}
```

**List all tasks**

```bash
curl http://localhost:8000/tasks
```

```json
[{"title": "Write report", "done": false, "id": 1}]
```

**Mark it as done**

`PUT` replaces the whole task, so send the title again. If you leave out `done`, it goes back to `false`.

```bash
curl -X PUT http://localhost:8000/tasks/1 -H "Content-Type: application/json" -d '{"title": "Write report", "done": true}'
```

```json
{"title": "Write report", "done": true, "id": 1}
```

**Delete it** (the response is empty)

```bash
curl -X DELETE http://localhost:8000/tasks/1
```

**Errors**

| Code | When | Response |
|---|---|---|
| 404 | The task does not exist | `{"detail": "Task not found"}` |
| 422 | The input is not valid, for example an empty title | The field and the reason |
| 500 | Unexpected error | `{"detail": "Internal Server Error"}`; the details are only in the logs |

## CI/CD pipeline

[The workflow](.github/workflows/ci-cd.yml) runs in GitHub Actions on every pull request and on every change to `main`.

```mermaid
flowchart LR
    test[Tests] --> build[Build image]
    sast[SAST: Bandit] --> build
    build --> deploy[Deploy to temporary kind cluster]
    deploy --> dast[DAST: OWASP ZAP]
    dast --> publish[Publish image, main only]
```

1. **Tests** and **SAST** run at the same time. The next steps start only if both pass.
2. **Build** creates the Docker image.
3. **Deploy** starts a temporary Kubernetes cluster and uses the same manifests as a local deployment.
4. **DAST** scans the API running in that cluster.
5. **Publish** sends the exact image that was tested and scanned to GitHub Container Registry, with the tag `latest` and the commit ID.

If any step fails, nothing is published. The scan reports can be downloaded from each run in the [Actions tab](https://github.com/chahyn/dev-ops/actions).

## Observability

### Metrics

`/metrics` gives two measurements for each route:

| Metric | Meaning |
|---|---|
| `http_requests_total` | Number of requests, by method, route and status code |
| `http_request_duration_seconds` | Response time, by method and route |

Prometheus collects them every 5 seconds and Grafana displays them:

![Grafana dashboard showing requests, response times and errors](docs/evidence/grafana-dashboard.png)

### Logs

The API writes one JSON line per request, so that tools can search the logs:

```json
{"time": "2026-12-19 12:16:41,864", "level": "INFO", "message": "request", "method": "GET", "path": "/tasks/150", "status": 200, "duration_ms": 0.38, "trace_id": "1b5010496142e748bd48c27e58250067"}
```

| Level | When |
|---|---|
| `INFO` | The request succeeded |
| `WARNING` | The request was refused (4xx) |
| `ERROR` | The API failed (5xx); unexpected errors include the stack trace |

### Tracing

OpenTelemetry records the steps of each request and sends them to Jaeger. To see the trace of a log line, copy its `trace_id` into the search box at the top of Jaeger. This is the trace of the log line above:

![Jaeger showing the trace of one request](docs/evidence/jaeger-trace-detail.png)

`/health` and `/metrics` are not traced, because they are called all the time and would hide the useful traces. Their logs show a trace ID made of zeros.

Traces are sent only if the `OTEL_EXPORTER_OTLP_ENDPOINT` variable contains an address. Docker Compose sets it to Jaeger. The local and Kubernetes versions do not set it, so they have metrics and logs but send no traces.

### Evidence

[Metrics](docs/evidence/metrics.txt) · [Logs](docs/evidence/logs.jsonl) · [Error log](docs/evidence/error-log.jsonl) (from a failure caused on purpose) · [List of traces](docs/evidence/jaeger-traces.png) · [Kubernetes resources](docs/evidence/kubernetes.txt)

## Security

| Scan | Tool | What it checks | Result |
|---|---|---|---|
| SAST | Bandit | The source code, without running it | [No issues](docs/evidence/sast-bandit.txt) |
| DAST | OWASP ZAP | The running API, by sending it requests | [2 low-risk issues](docs/evidence/dast-zap-before.md), then [no warnings after the fix](docs/evidence/dast-zap-after.md) |

ZAP found that two security headers were missing, `X-Content-Type-Options` and `Cross-Origin-Resource-Policy`. They are now added to every response, and a test checks them.

The container runs as a non-root user. In Kubernetes, its file system is also read-only and it has no extra Linux privileges.

To run the code scan yourself:

```bash
pip install bandit
bandit -r app
```

## Limits

- **Tasks are lost on restart**, because they are kept in memory and not in a database.
- **Only one copy of the API can run.** Several copies would each have their own list of tasks.
- **There is no login.** Anyone who can reach the API can change the tasks.

## Troubleshooting

| Problem | Solution |
|---|---|
| `error during connect` or `Cannot connect to the Docker daemon` | Start Docker Desktop and wait until it is running |
| `port is already allocated` | Another program uses the port. Stop it, or run `docker compose down` if the project is already running |
| The dashboard or Jaeger is empty | Send a few requests, then wait about 10 seconds |
| PowerShell refuses to run `Activate.ps1` | Run `Set-ExecutionPolicy -Scope Process RemoteSigned`, then try again |
| Kubernetes still runs an old image | Delete the cluster with `kind delete cluster --name dev-ops`, then deploy again |

## Report and presentation

- [Final report](docs/report.pdf), written in LaTeX ([source](docs/report.tex))
- [Presentation](docs/presentation.html) and its [speaker notes](docs/speaker-notes.md)

GitHub shows the code of the presentation instead of the slides. To present, open `docs/presentation.html` from your copy of the project in a browser. Use the arrow keys to move and `F` for full screen. It works offline.

To rebuild the report:

```bash
cd docs
pdflatex report.tex
```
