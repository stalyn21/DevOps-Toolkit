import logging
import sys


def get_logger() -> logging.Logger:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log = logging.getLogger("shop")
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    log.propagate = False
    return log


if __name__ == "__main__":
    # The fields of an event are in record.fields.
    get_logger().info("order created", extra={"fields": {"order_id": "A-17", "amount": 12.5}})
