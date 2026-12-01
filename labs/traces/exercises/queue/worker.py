import queue
import threading

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import SpanKind

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("shop")
pending: queue.Queue = queue.Queue()


def produce(order: str) -> None:
    with tracer.start_as_current_span("orders send", kind=SpanKind.PRODUCER, attributes={"order": order}):
        pending.put({"order": order})


def consume() -> None:
    while (message := pending.get()) is not None:
        with tracer.start_as_current_span("orders process", kind=SpanKind.CONSUMER, attributes={"order": message["order"]}):
            pass


thread = threading.Thread(target=consume)
thread.start()
for number in ("A-1", "A-2", "A-3"):
    produce(number)
pending.put(None)
thread.join()
