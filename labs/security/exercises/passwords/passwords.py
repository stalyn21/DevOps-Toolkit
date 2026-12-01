import hashlib


def store(password: str) -> str:
    """The value that is stored in the database."""
    return hashlib.sha256(password.encode()).hexdigest()


def verify(password: str, stored: str) -> bool:
    return hashlib.sha256(password.encode()).hexdigest() == stored


def needs_update(stored: str) -> bool:
    """After a correct entry: must the value be calculated again?"""
    return False
