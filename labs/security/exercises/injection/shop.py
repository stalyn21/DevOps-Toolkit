import sqlite3
import subprocess
from pathlib import Path


def search(database: sqlite3.Connection, text: str) -> list[tuple]:
    """Products whose name contains the text."""
    return database.execute(f"SELECT name, price FROM products WHERE name LIKE '%{text}%'").fetchall()


def listing(database: sqlite3.Connection, order: str) -> list[tuple]:
    """All the products, ordered by name or by price."""
    return database.execute(f"SELECT name, price FROM products ORDER BY {order}").fetchall()


def read(folder: Path, name: str) -> str:
    """The content of a file of the folder."""
    return (Path(folder) / name).read_text()


def lines(path: Path | str) -> int:
    """The number of lines of a file, with the command grep. The last one may not end in a line break."""
    result = subprocess.run(f"grep -c '' {path}", shell=True, capture_output=True, text=True, check=True)
    return int(result.stdout)
