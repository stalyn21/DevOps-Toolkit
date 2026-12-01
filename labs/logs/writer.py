"""Writes the logs of a shop, in JSON, to /logs/shop.log, and rotates them."""

import json
import logging
import random
import time
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler

ROUTES = ["/products", "/cart", "/orders"]


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        event = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "service": "shop",
            "message": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            event["exception"] = self.formatException(record.exc_info)
        return json.dumps(event)


handler = RotatingFileHandler("/logs/shop.log", maxBytes=2_000_000, backupCount=1)
handler.setFormatter(JsonFormatter())
log = logging.getLogger("shop")
log.addHandler(handler)
log.setLevel(logging.INFO)

while True:
    status = 500 if random.random() < 0.05 else 200
    fields = {
        "route": random.choice(ROUTES),
        "status": status,
        "duration_ms": round(random.lognormvariate(3, 0.6), 1),
        "trace_id": f"{random.getrandbits(128):032x}",
    }
    if status == 500:
        try:
            raise ConnectionError("the payment service does not answer")
        except ConnectionError:
            log.exception("request failed", extra={"fields": fields})
    else:
        log.info("request handled", extra={"fields": fields})
    time.sleep(0.2)
