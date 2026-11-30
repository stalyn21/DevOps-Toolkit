"""Exits with 0 if a text appears in any layer or metadata of a saved image."""

import gzip
import sys
import tarfile


def contents(path):
    with tarfile.open(path) as image:
        for member in image.getmembers():
            if not member.isfile():
                continue
            data = image.extractfile(member).read()
            if data[:2] == b"\x1f\x8b":
                data = gzip.decompress(data)
            elif data[:4] == b"\x28\xb5\x2f\xfd":
                sys.exit("zstd layers are not supported")
            yield data


sys.exit(not any(sys.argv[2].encode() in data for data in contents(sys.argv[1])))
