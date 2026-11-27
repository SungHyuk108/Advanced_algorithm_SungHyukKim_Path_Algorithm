"""보너스 실험 실행. 같은 지도에서 휴리스틱 다섯 가지로 A*를 돌려 CSV로 저장한다.

사용 예 (저장소 맨 위 폴더에서)
  python -m src.bonus.run              # 크기 50, 100 · 지도 20장 · 시간 3회 중앙값
  python -m src.bonus.run --quick      # 크기 30 · 지도 3장 · 시간 1회

지도 두 종류
  mud    : 본 실험의 조건 ③ (장애물 20% + 진흙 30%, 지형 2가지)
  varied : 지형 5가지 + 도로 (src/bonus/terrain.py)
검사: 최소 비용이 보장되는 휴리스틱은 h0(다익스트라)와 비용이 같아야 한다. 어긋나면 멈춘다.
"""
from __future__ import annotations

import argparse
import csv
import gc
import json
import statistics
import time
from pathlib import Path

from ..grid import make_grid
from .heuristics import ORDER, make_heuristics, terrain_scales
from .search import astar_with
from .terrain import make_varied_grid

MAPS = {"mud": lambda n, seed: make_grid(n, "walls_mud", seed), "varied": make_varied_grid}
FIELDS = ["terrain", "n", "seed", "heuristic", "admissible", "expanded", "updates", "time_ms",
          "cost", "opt_cost", "excess_pct", "scale_min", "scale_common", "scale_avg"]


def timed(grid, h, reps: int):
    """reps번 돌려 시간 중앙값(ms)과 결과. 측정 중에는 가비지 컬렉션을 끈다."""
    times, result = [], None
    for _ in range(reps):
        gc.collect()
        gc.disable()
        t0 = time.perf_counter()
        result = astar_with(grid, h)
        times.append((time.perf_counter() - t0) * 1000)
        gc.enable()
    return result, statistics.median(times)


def run_map(terrain: str, n: int, seed: int, reps: int) -> list:
    grid = MAPS[terrain](n, seed)
    scales = terrain_scales(grid)
    results = {name: (timed(grid, h, reps), ok) for name, (h, ok) in make_heuristics(grid).items()}
    opt = results["h0"][0][0].cost
    rows = []
    for name in ORDER:
        (r, ms), ok = results[name]
        if ok and r.cost != opt:
            raise RuntimeError(f"{terrain} n={n} seed={seed} {name}: 보장된 휴리스틱인데 비용 {r.cost} ≠ 최소 {opt}")
        rows.append({"terrain": terrain, "n": n, "seed": seed, "heuristic": name, "admissible": ok,
                     "expanded": r.expanded, "updates": r.updates, "time_ms": round(ms, 4),
                     "cost": r.cost, "opt_cost": opt, "excess_pct": round((r.cost - opt) / opt * 100, 4),
                     "scale_min": scales["min"], "scale_common": scales["common"],
                     "scale_avg": round(scales["avg"], 4)})
    return rows


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="보너스 실험: 지형 다양화와 휴리스틱 비교")
    p.add_argument("--sizes", type=int, nargs="+", default=[50, 100])
    p.add_argument("--seeds", type=int, default=20)
    p.add_argument("--reps", type=int, default=3)
    p.add_argument("--out", type=Path, default=Path("results/bonus/bonus.csv"))
    p.add_argument("--quick", action="store_true")
    a = p.parse_args(argv)
    if a.quick:
        a.sizes, a.seeds, a.reps, a.out = [30], 3, 1, Path("results/bonus/quick.csv")
    t0, rows = time.perf_counter(), []
    for terrain in MAPS:
        for n in a.sizes:
            for seed in range(a.seeds):
                rows += run_map(terrain, n, seed, a.reps)
            print(f"[{terrain:6s}] n={n:<4d} 지도 {a.seeds}장 완료", flush=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    info = {"elapsed_s": round(time.perf_counter() - t0, 1), "rows": len(rows),
            "args": {k: str(v) for k, v in vars(a).items()}}
    a.out.with_name(a.out.stem + "_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2),
                                                          encoding="utf-8")
    print(f"{len(rows)}행 저장: {a.out}")


if __name__ == "__main__":
    main()
