# Speaker notes

Aim for about 7 minutes, then a short demo and the questions.

1. **Title.** A small REST API taken through a full DevOps workflow.
2. **A small REST API.** Five operations on tasks. FastAPI checks the input. The assignment allows 150 lines; this uses 135.
3. **One Dockerfile, three places.** Compose adds the monitoring tools. GitHub Actions tests in a temporary cluster. kind runs the published image.
4. **CI/CD.** Tests and SAST run together. If both pass, the image is built, deployed to a temporary cluster and scanned. It is published only from `main`, and only if everything passed.
5. **Metrics.** Real numbers from a demo run. Prometheus reads `/metrics` every 5 seconds and Grafana shows the dashboard. "Not found" and "Invalid" are errors made on purpose by the client, not failures of the API.
6. **From log to trace.** Each log line has a trace ID. Searching for it in Jaeger shows the same request in detail.
7. **Security.** Bandit reads the code. ZAP tests the running API. ZAP found two missing headers; they were added with a test, and the next scan had no warnings.
8. **Kubernetes.** The Service receives the requests and sends them to the pod. Kubernetes calls `/health` to check the pod and restarts it if it stops answering.
9. **Lessons learned.** Use your own words and examples.
10. **Thank you.** Then the questions.

## Demo

1. Create a task at http://localhost:8000/docs
2. Show the dashboard at http://localhost:3000/d/task-api
3. Show the trace at http://localhost:16686

## Likely questions

- **Why only one replica?** Tasks are in memory, so two pods would have two different lists. A shared database would be needed first.
- **What is the difference between SAST and DAST?** SAST reads the code without running it. DAST sends requests to the running application.
- **Why does the log say 0.38 ms and the trace 1.5 ms?** The log measures the time until the API has its response ready. The trace also includes sending the response and the tracing itself.
- **What happens if a scan fails?** The pipeline stops and the image is not published.
