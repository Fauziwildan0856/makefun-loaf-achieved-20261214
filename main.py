# SPDX-License-Identifier: MIT
"""Entry for make.fun bounty "Loaf Achieved: A Flour-Dusted Robot's First Sourdough".

Copies the bundled picture (image.jpg, next to this file) to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output) and verifies the copy
byte-for-byte against the expected SHA-256 before reporting success.
"""

import hashlib
import os
import shutil
import struct
import sys

EXPECTED_SHA256 = "b1e621426d7ba9cdb52694f32649449fa237d04373f08dd4f1156c0cbee2e85f"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1048576  # 1 MiB gate


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fail(message):
    print(f"FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def check_jpeg(path, label):
    with open(path, "rb") as handle:
        data = handle.read()
    if len(data) < 4 or data[:2] != b"\xff\xd8" or data[-2:] != b"\xff\xd9":
        fail(f"{label} is not a complete JPEG (missing FF D8 / FF D9 markers): {path}")
    return len(data)


def jpeg_dimensions(path, label):
    """Read (width, height) from the JPEG Start-Of-Frame segment."""
    with open(path, "rb") as handle:
        data = handle.read()
    pos = 2  # skip SOI (FF D8), already verified by check_jpeg
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            break
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0 / SOF1 / SOF2
            height, width = struct.unpack(">HH", data[pos + 5 : pos + 9])
            return width, height
        segment_length = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        pos += 2 + segment_length
    fail(f"{label} has no readable JPEG frame header (SOF segment): {path}")


def check_dimensions(path, label):
    width, height = jpeg_dimensions(path, label)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        fail(
            f"{label} is {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}: {path}"
        )


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "image.jpg")
    if not os.path.isfile(source):
        fail(f"bundled picture not found: {source}")

    source_size = check_jpeg(source, "source image.jpg")
    if source_size > MAX_BYTES:
        fail(f"source image.jpg is {source_size} bytes, over the {MAX_BYTES}-byte gate")
    source_hash = sha256_of(source)
    if source_hash != EXPECTED_SHA256:
        fail(f"source image.jpg sha256 {source_hash} != expected {EXPECTED_SHA256}")
    check_dimensions(source, "source image.jpg")

    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)
    destination = os.path.join(output_dir, "entry.png")
    shutil.copyfile(source, destination)

    copied_size = check_jpeg(destination, "copied entry.png")
    if copied_size != source_size:
        fail(f"copied entry.png is {copied_size} bytes, source is {source_size} bytes")
    if copied_size > MAX_BYTES:
        fail(f"copied entry.png is {copied_size} bytes, over the {MAX_BYTES}-byte gate")
    copied_hash = sha256_of(destination)
    if copied_hash != EXPECTED_SHA256:
        fail(f"copied entry.png sha256 {copied_hash} != expected {EXPECTED_SHA256}")
    check_dimensions(destination, "copied entry.png")

    print(f"OK entry.png {copied_size} bytes sha256={copied_hash}")


if __name__ == "__main__":
    main()
