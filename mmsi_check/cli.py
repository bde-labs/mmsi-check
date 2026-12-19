"""Command-line interface for saved maritime identities."""

import os
import sys
from typing import Optional, Sequence

USAGE = "usage: python3 -B -m mmsi_check FILE\n"
HELP = "mmsi-check reads one saved nine-digit maritime identity and prints its class.\n" + USAGE


def classify(value: bytes) -> str:
    if value == b"009990000":
        return "all-coast"
    if value.startswith(b"00"):
        return "coast"
    if value.startswith(b"0"):
        return "group-ship"
    if value.startswith(b"111"):
        return "aircraft"
    if value.startswith(b"99"):
        return "aton"
    if value.startswith(b"98"):
        return "craft"
    if value.startswith((b"970", b"972", b"974")):
        return "device"
    if value.startswith(b"979"):
        return "amrd-b"
    if value.startswith(b"8"):
        return "handheld"
    return "ship"


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) == 1 and args[0] in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    if len(args) != 1 or (args[0].startswith("-") and args[0] != "-"):
        sys.stderr.write(USAGE)
        return 2
    try:
        fd = os.open(args[0], os.O_RDONLY)
        try:
            data = os.read(fd, 65)
        finally:
            os.close(fd)
    except OSError:
        print("error unreadable")
        return 1
    if len(data) == 65:
        print("error too-large")
        return 1
    if data.endswith(b"\n"):
        data = data[:-1]
    if any(byte < 48 or byte > 57 for byte in data):
        print("error bad-char")
        return 1
    if len(data) != 9:
        print("error bad-length")
        return 1
    print("mmsi {} {}".format(classify(data), data.decode("ascii")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
