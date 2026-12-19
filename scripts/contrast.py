#!/usr/bin/env python3
"""
WCAG 2.2 contrast ratio between two colours.

    python scripts/contrast.py "#999999" "#FFFFFF"
    python scripts/contrast.py 777 fff

Prints the ratio and whether it passes for body text (4.5:1),
large text (3:1) and UI components / graphics (3:1). No dependencies.
"""
import sys


def parse_hex(value: str) -> tuple[float, float, float]:
    h = value.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6 or any(c not in "0123456789abcdefABCDEF" for c in h):
        raise ValueError(f"Not a hex colour: {value!r}")
    return tuple(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def luminance(rgb: tuple[float, float, float]) -> float:
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = luminance(parse_hex(a)), luminance(parse_hex(b))
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__.strip())
        sys.exit(1)
    ratio = contrast(sys.argv[1], sys.argv[2])
    mark = lambda ok: "PASS" if ok else "FAIL"
    print(f"Contrast {sys.argv[1]} on {sys.argv[2]}: {ratio:.2f}:1")
    print(f"  Body text (4.5:1)         {mark(ratio >= 4.5)}")
    print(f"  Large text (3:1)          {mark(ratio >= 3)}")
    print(f"  UI components (3:1)       {mark(ratio >= 3)}")


if __name__ == "__main__":
    main()
