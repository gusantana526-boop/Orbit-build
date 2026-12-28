#!/usr/bin/env python3
"""CI-only workaround: the 8-term UInt64 bit-or chain in AppleMediaResiliencyFeedback.swift
blows up the Swift type checker on Xcode 16.4 ("unable to type-check this expression in
reasonable time"). Rewrite it as a loop. Semantics are identical (big-endian 64-bit build).
Idempotent; fails loudly if the pinned source changes shape.
"""

import re
import sys
from pathlib import Path

TARGET = Path(
    "Packages/rootshell-vnc/Sources/RFBTransport/Session/AppleMediaResiliencyFeedback.swift"
)

OLD = re.compile(
    r"    let ntpTimestamp = UInt64\(rtcp\[base \+ 8\]\) << 56\n"
    r"(?:        \| UInt64\(rtcp\[base \+ (?:9|10|11|12|13|14)\]\) << (?:48|40|32|24|16|8)\n)*"
    r"        \| UInt64\(rtcp\[base \+ 15\]\)\n"
)

NEW = (
    "    var ntpTimestamp: UInt64 = 0\n"
    "    for offset in 8...15 {\n"
    "        ntpTimestamp = (ntpTimestamp << 8) | UInt64(rtcp[base + offset])\n"
    "    }\n"
)


def main() -> int:
    if not TARGET.is_file():
        print(f"missing source: {TARGET}", file=sys.stderr)
        return 1
    src = TARGET.read_text()
    if "for offset in 8...15 {" in src:
        print("already patched")
        return 0
    patched, count = OLD.subn(NEW, src, count=1)
    if count != 1:
        print("pattern not found - pinned VNC source changed, review the workaround", file=sys.stderr)
        return 1
    TARGET.write_text(patched)
    print(f"patched {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
