"""보너스 그래프 만들기.

사용 예 (저장소 맨 위 폴더에서)
  python -m src.bonus.figures                       # results/bonus/bonus.csv → results/figures/
  python -m src.bonus.figures --csv results/bonus/quick.csv --out results/bonus/quick_figures
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from .fig_map import plot_map  # noqa: E402
from .fig_tradeoff import plot_tradeoff  # noqa: E402


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="보너스 실험 그래프")
    p.add_argument("--csv", type=Path, default=Path("results/bonus/bonus.csv"))
    p.add_argument("--out", type=Path, default=Path("results/figures"))
    a = p.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    with a.csv.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    plot_tradeoff(rows, a.out / "bonus_heuristics.png")
    plot_map(a.out / "bonus_map.png")
    print(f"보너스 그래프 저장: {a.out}")


if __name__ == "__main__":
    main()
