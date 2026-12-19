"""Metrics, structured logs, tracing and security headers for every request."""
import json
import logging
import os
import sys
import time

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter("http_requests_total", "Request count", ["method", "path", "status"])
DURATION = Histogram("http_request_duration_seconds", "Response time", ["method", "path"])
logger = logging.getLogger("task-api")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {"time": self.formatTime(record), "level": record.levelname,
                 "message": record.getMessage(), **getattr(record, "fields", {})}
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def setup_observability(app: FastAPI) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)

    provider = TracerProvider(resource=Resource.create({"service.name": "task-api"}))
    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):  # traces are only sent when configured
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))

    @app.middleware("http")
    async def observe(request: Request, call_next) -> Response:
        start, error = time.perf_counter(), None
        try:
            response = await call_next(request)
        except Exception as exc:
            error = exc
            response = JSONResponse({"detail": "Internal Server Error"}, status_code=500)
        # Security headers requested by the OWASP ZAP scan.
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        duration = time.perf_counter() - start
        # The route template (/tasks/{task_id}) keeps the number of metric series small.
        path = getattr(request.scope.get("route"), "path", "unmatched")
        REQUESTS.labels(request.method, path, response.status_code).inc()
        DURATION.labels(request.method, path).observe(duration)
        level = logging.ERROR if response.status_code >= 500 else (
            logging.WARNING if response.status_code >= 400 else logging.INFO)
        trace_id = trace.get_current_span().get_span_context().trace_id
        logger.log(level, "request", exc_info=error, extra={"fields": {
            "method": request.method, "path": request.url.path, "status": response.status_code,
            "duration_ms": round(duration * 1000, 2), "trace_id": f"{trace_id:032x}"}})
        return response

    @app.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider, excluded_urls="health,metrics")
