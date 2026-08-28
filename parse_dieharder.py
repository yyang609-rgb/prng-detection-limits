"""Parse dieharder log files into a CSV summary."""
import csv
import re
import sys
from pathlib import Path

# A passed/weak/failed line in dieharder output looks like:
#   diehard_birthdays|   0|       100|     100|0.18662568|  PASSED
# or
#   diehard_birthdays|   0|       100|     100|0.99987654|  WEAK
# or
#   sts_monobit      |   1|    100000|     100|0.00000000|  FAILED
LINE = re.compile(
    r"^\s*(?P<test>\S[\S ]*?)\s*\|"
    r"\s*(?P<ntup>\d+)\s*\|"
    r"\s*(?P<tsamp>\d+)\s*\|"
    r"\s*(?P<psamp>\d+)\s*\|"
    r"\s*(?P<p>[\d.]+)\s*\|"
    r"\s*(?P<verdict>PASSED|WEAK|FAILED)\s*$"
)


def parse(path):
    rows = []
    for line in path.read_text().splitlines():
        m = LINE.match(line)
        if m:
            rows.append({
                "generator": path.stem,
                "test": m.group("test").strip(),
                "ntup": int(m.group("ntup")),
                "tsamples": int(m.group("tsamp")),
                "psamples": int(m.group("psamp")),
                "p_value": float(m.group("p")),
                "verdict": m.group("verdict"),
            })
    return rows


def main():
    log_dir = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("dieharder_summary.csv")

    all_rows = []
    for log in sorted(log_dir.glob("*.log")):
        rows = parse(log)
        all_rows.extend(rows)
        print(f"{log.name}: {len(rows)} test results")

    if not all_rows:
        print("No results parsed!", file=sys.stderr)
        sys.exit(1)

    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    print(f"wrote {out} ({len(all_rows)} rows)")

    # Quick summary
    from collections import defaultdict, Counter
    by_gen = defaultdict(Counter)
    for r in all_rows:
        by_gen[r["generator"]][r["verdict"]] += 1

    print("\nVerdict counts per generator:")
    print(f"{'generator':14s} | {'PASSED':>7s} | {'WEAK':>5s} | {'FAILED':>7s}")
    print("-" * 45)
    for gen, c in sorted(by_gen.items()):
        print(f"{gen:14s} | {c['PASSED']:7d} | {c['WEAK']:5d} | {c['FAILED']:7d}")


if __name__ == "__main__":
    main()
