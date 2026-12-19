"""Recompute the eight rows of report figure 2 from the archived experiment."""
import csv
import gzip
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FULL = ROOT / "results/full"


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as source:
        yield from csv.DictReader(source)


def check():
    seeds = json.loads((FULL / "config.json").read_text(encoding="utf-8"))["seeds"]
    keys = {(m, seed) for m in ("C", "D") for seed in seeds}

    # A missing observation is distinct from a hit at the last attempt.
    saturation = {}
    for row in read_csv(FULL / "coverage.csv"):
        key = row["method"], int(row["seed"])
        if (key in keys and row["lines"] == row["total_lines"]
                and row["arms"] == row["total_arms"]):
            saturation.setdefault(key, int(row["index"]))

    first = {}
    with gzip.open(FULL / "cases.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            key = row["method"], row["seed"]
            if key in keys and "M4" in row.get("detected", {}):
                first.setdefault(key, row["index"])

    quality = {(r["method"], int(r["seed"])): int(r["both_i"])
               for r in read_csv(ROOT / "extension/data/full/quality.csv")
               if r["method"] in ("C", "D")}
    recorded = {(r["method"], r["seed"]): r["index"]
                for r in json.loads((FULL / "firsts.json").read_text(encoding="utf-8"))
                if r["mutant"] == "M4" and r["method"] in ("C", "D")}
    if saturation.keys() != keys or saturation != quality or first != recorded:
        raise ValueError("Figure 2: raw records disagree with quality.csv or firsts.json")

    print("seed  C: coverage / M4     D: coverage / M4")
    rows = []
    for seed in seeds:
        c, d = ("C", seed), ("D", seed)
        values = seed, saturation[c], first.get(c, 0), saturation[d], first.get(d, 0)
        rows.append("/".join(map(str, values)))
        print(f"{seed}  {saturation[c]:>5} / {first.get(c, '-'):>4}         "
              f"{saturation[d]:>5} / {first.get(d, '-'):>4}")

    latex = (HERE / "report.tex").read_text(encoding="utf-8")
    if re.findall(r"\b\d+(?:/\d+){4}\b", latex) != rows:
        raise ValueError("Figure 2: update the seed rows in report.tex")
    print("Figure 2 matches both archives. '-' means no M4 detection.")


if __name__ == "__main__":
    check()
