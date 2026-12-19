# Task List API

[![CI/CD](https://github.com/chahyn/dev-ops/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/chahyn/dev-ops/actions/workflows/ci-cd.yml)

A small REST API to create, list, view, update and delete tasks, taken through a full DevOps workflow: tests, CI/CD, Docker, observability, security scans and Kubernetes.

Tasks are kept in memory, so they are lost when the service restarts.

## Setup

| To do this | You need |
|---|---|
| Run the API and its tests | Python 3.13 |
| Run the full stack | Docker with Docker Compose |
| Deploy to Kubernetes | Docker, [kind](https://kind.sigs.k8s.io/) and kubectl |

```bash
git clone https://github.com/chahyn/dev-ops.git
cd dev-ops
```

## Run locally

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
uvicorn app.main:app --no-access-log
```

The API is at http://localhost:8000. You can try every endpoint from the browser at http://localhost:8000/docs.

## Run with Docker

Run only the API, using the published image:

```bash
docker run --rm -p 8000:8000 ghcr.io/chahyn/dev-ops:latest
```

Or run the API with its monitoring tools:

```bash
docker compose up -d --build
docker compose down             # stop everything
```

| Service | Address |
|---|---|
| API | http://localhost:8000 |
| Grafana dashboard | http://localhost:3000/d/task-api |
| Prometheus | http://localhost:9090 |
| Jaeger (traces) | http://localhost:16686 |

## Deploy to Kubernetes

```bash
kind create cluster --config kind-config.yaml
kubectl apply -f k8s/
kubectl rollout status deployment/task-api
```

The API is at http://localhost:8080. To remove the cluster, run `kind delete cluster --name dev-ops`.

## API examples

| Method | Path | Action | Success |
|---|---|---|---|
| `GET` | `/tasks` | List all tasks | 200 |
| `POST` | `/tasks` | Create a task | 201 |
| `GET` | `/tasks/{id}` | View one task | 200 |
| `PUT` | `/tasks/{id}` | Update a task | 200 |
| `DELETE` | `/tasks/{id}` | Delete a task | 204 |
| `GET` | `/health` | Health check | 200 |
| `GET` | `/metrics` | Prometheus metrics | 200 |

An unknown task returns 404. A missing, empty or over-long title (more than 100 characters) returns 422.

These examples are for Bash. On Windows, use Git Bash or the `/docs` page.

```bash
curl -X POST localhost:8000/tasks -H "Content-Type: application/json" -d '{"title": "Write report"}'
# {"title":"Write report","done":false,"id":1}

curl localhost:8000/tasks
# [{"title":"Write report","done":false,"id":1}]

curl -X PUT localhost:8000/tasks/1 -H "Content-Type: application/json" -d '{"title": "Write report", "done": true}'
# {"title":"Write report","done":true,"id":1}

curl -X DELETE localhost:8000/tasks/1
```

## CI/CD pipeline

[The workflow](.github/workflows/ci-cd.yml) runs on every pull request and on `main`:

1. Run the tests, and scan the code with Bandit (SAST).
2. Build the image and deploy it to a temporary kind cluster.
3. Scan the deployed API with OWASP ZAP (DAST).
4. On `main` only, publish that same image to GitHub Container Registry.

If any step fails, the image is not published.

## Observability

- **Metrics:** `/metrics` exposes the request count and response time for each route.
- **Logs:** one JSON line per request, with its status, duration and trace ID. Unexpected errors include the stack trace.
- **Tracing:** OpenTelemetry sends traces to the address in `OTEL_EXPORTER_OTLP_ENDPOINT`. Docker Compose sets it to Jaeger. If it is not set, no traces are sent.

![Grafana dashboard](docs/evidence/grafana-dashboard.png)

## Evidence and report

- Observability: [metrics](docs/evidence/metrics.txt), [logs](docs/evidence/logs.jsonl), [trace list](docs/evidence/jaeger-traces.png), [one trace](docs/evidence/jaeger-trace-detail.png)
- Security: [Bandit result](docs/evidence/sast-bandit.txt), [ZAP before the fix](docs/evidence/dast-zap-before.md), [ZAP after the fix](docs/evidence/dast-zap-after.md)
- Kubernetes: [running resources](docs/evidence/kubernetes.txt)
- [Final report](docs/report.pdf) and [presentation](docs/presentation.pptx)
