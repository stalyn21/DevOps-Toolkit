from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("shop")


def database() -> None:
    raise ConnectionError("the database does not answer")


attempts = 0


def unstable() -> None:
    global attempts
    attempts += 1
    if attempts == 1:
        raise TimeoutError("too slow")


def handle(case: str) -> int:
    with tracer.start_as_current_span("GET /orders/{id}") as span:
        span.set_attribute("case", case)
        status = 200
        if case == "database":
            try:
                database()
            except ConnectionError:
                status = 500
        elif case == "not-found":
            status = 404
        elif case == "retry":
            try:
                unstable()
            except TimeoutError:
                unstable()
        span.set_attribute("http.response.status_code", status)
        return status


for name in ("ok", "database", "not-found", "retry"):
    handle(name)
