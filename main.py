#!/usr/bin/env python3
"""
shrink.py - A file size analyzer that finds what's eating your disk space.

Usage:
    python shrink.py                      # Scan current directory
    python shrink.py ~/Downloads          # Scan a specific path
    python shrink.py -n 20               # Show top 20 files (default: 10)
    python shrink.py --min-size 10mb     # Only show files >= 10 MB
    python shrink.py --ext .log .tmp     # Filter by extension
"""

import argparse
import os
import sys
from pathlib import Path


def parse_size(size_str: str) -> int:
    units = {"b": 1, "kb": 1024, "mb": 1024**2, "gb": 1024**3}
    size_str = size_str.strip().lower()
    for suffix, multiplier in units.items():
        if size_str.endswith(suffix):
            return int(float(size_str[: -len(suffix)]) * multiplier)
    return int(size_str)


def format_size(size_bytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size_bytes) < 1024:
            return f"{size_bytes:6.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def bar(fraction: float, width: int = 20) -> str:
    filled = int(fraction * width)
    return f"{'█' * filled}{'░' * (width - filled)}"


def scan_files(root: Path, min_size: int, extensions: list[str] | None) -> list[tuple[Path, int]]:
    files = []
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            filepath = Path(dirpath) / name
            try:
                size = filepath.stat().st_size
            except (PermissionError, OSError):
                continue

            if size < min_size:
                continue
            if extensions and filepath.suffix.lower() not in extensions:
                continue

            files.append((filepath, size))

    return sorted(files, key=lambda f: f[1], reverse=True)


def summarize(root: Path, files: list[tuple[Path, int]]) -> dict:
    total = sum(s for _, s in files)
    by_ext: dict[str, int] = {}
    for path, size in files:
        ext = path.suffix.lower() or "(no ext)"
        by_ext[ext] = by_ext.get(ext, 0) + size
    top_ext = sorted(by_ext.items(), key=lambda x: x[1], reverse=True)[:5]
    return {"total": total, "count": len(files), "top_ext": top_ext}


def main() -> None:
    parser = argparse.ArgumentParser(description="Find what's eating your disk space.")
    parser.add_argument("path", nargs="?", default=".", help="Directory to scan")
    parser.add_argument("-n", "--top", type=int, default=10, help="Number of largest files to show")
    parser.add_argument("--min-size", type=str, default="0", help="Minimum file size (e.g. 1mb, 500kb)")
    parser.add_argument("--ext", nargs="+", help="Filter by extensions (e.g. .log .zip)")
    args = parser.parse_args()

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"Error: {root} is not a directory.")
        sys.exit(1)

    min_size = parse_size(args.min_size)
    extensions = [e if e.startswith(".") else f".{e}" for e in args.ext] if args.ext else None

    print(f"\n🔍 Scanning {root} ...\n")
    files = scan_files(root, min_size, extensions)

    if not files:
        print("No files found matching your criteria.")
        return

    stats = summarize(root, files)
    largest = files[0][1]
    top_files = files[: args.top]

    print(f"  Found {stats['count']:,} files totaling {format_size(stats['total'])}\n")
    print(f"  {'SIZE':>10}  {'':20}  PATH")
    print(f"  {'─' * 10}  {'─' * 20}  {'─' * 40}")

    for filepath, size in top_files:
        try:
            rel = filepath.relative_to(root)
        except ValueError:
            rel = filepath
        fraction = size / largest if largest > 0 else 0
        print(f"  {format_size(size)}  {bar(fraction)}  {rel}")

    if stats["top_ext"]:
        print(f"\n  Top extensions by size:")
        for ext, size in stats["top_ext"]:
            print(f"    {ext:12s} {format_size(size)}")

    print()


if __name__ == "__main__":
    main()
