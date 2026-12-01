from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("shop")


def get_order(order_id: int) -> None:
    with tracer.start_as_current_span(f"GET /orders/{order_id}"):
        pass


def get_cart(user_id: int) -> None:
    with tracer.start_as_current_span(f"GET /users/{user_id}/cart"):
        pass


for number in range(1000, 1020):
    get_order(number)
    get_cart(number + 5000)
