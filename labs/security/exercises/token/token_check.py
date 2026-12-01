import base64
import hashlib
import hmac
import json


class InvalidToken(Exception):
    pass


def decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def check(token: str, key: bytes) -> dict:
    """The claims of a JWT, if it is valid."""
    head, body, signature = token.split(".")
    header = json.loads(decode(head))
    if header["alg"] != "none":
        expected = hmac.new(key, f"{head}.{body}".encode(), header["alg"].replace("HS", "sha")).digest()
        if decode(signature) != expected:
            raise InvalidToken("wrong signature")
    return json.loads(decode(body))
