"""지형이 여러 가지인 지도.

본 실험의 조건 ③은 지형이 잔디(1)와 진흙(5) 두 가지뿐이라, 맨해튼 거리 힌트가 "남은 길이 전부 잔디"라는
가정과 거의 맞아떨어진다. 여기서는 비용이 다른 지형을 늘리고, 잔디보다 싼 도로를 깔아
"어떤 지형을 기준으로 힌트를 잡을까"가 실제로 갈리게 만든다.

- 비용(칸에 들어갈 때 냄): 도로 1, 잔디 2, 수풀 3, 진흙 6, 늪 10, 벽은 못 들어감
- 배치: 시작·목표를 뺀 칸에서 전체의 벽 15% · 수풀 20% · 진흙 15% · 늪 5%를 무작위로, 나머지는 잔디
- 도로: 가로 2줄 + 세로 2줄을 지도 끝에서 끝까지 깔고, 그 자리의 다른 지형(벽 포함)을 덮는다
- 목표에 갈 수 없으면 같은 난수 생성기로 다시 뽑는다 (본 실험의 지도 생성과 같은 방식)
"""
from __future__ import annotations

import random

from ..grid import INF, Grid, count_of, is_reachable

TERRAIN_COST = {"road": 1, "grass": 2, "bush": 3, "mud": 6, "swamp": 10}
SHARE_PCT = {"wall": 15, "bush": 20, "mud": 15, "swamp": 5}   # 전체 칸 수 대비 %
ROAD_LINES = 2                                                # 가로, 세로 각각


def make_varied_grid(n: int, seed: int, max_attempts: int = 1000) -> Grid:
    """n×n 지도. 시작 (0, 0), 목표 (n−1, n−1). 같은 (n, seed)면 같은 지도."""
    cells = n * n
    start, goal = 0, cells - 1
    candidates = [i for i in range(cells) if i not in (start, goal)]
    counts = {kind: count_of(cells, pct) for kind, pct in SHARE_PCT.items()}
    rng = random.Random(seed)
    for attempt in range(1, max_attempts + 1):
        cost = [TERRAIN_COST["grass"]] * cells
        picked = rng.sample(candidates, sum(counts.values()))
        pos = 0
        for kind, k in counts.items():
            for i in picked[pos:pos + k]:
                cost[i] = INF if kind == "wall" else TERRAIN_COST[kind]
            pos += k
        for y in rng.sample(range(1, n - 1), ROAD_LINES):      # 가로 도로
            for x in range(n):
                cost[y * n + x] = TERRAIN_COST["road"]
        for x in rng.sample(range(1, n - 1), ROAD_LINES):      # 세로 도로
            for y in range(n):
                cost[y * n + x] = TERRAIN_COST["road"]
        grid = Grid(n, n, cost, start, goal, condition="varied", seed=seed, attempts=attempt)
        if is_reachable(grid):
            return grid
    raise RuntimeError(f"{max_attempts}번 안에 도달 가능한 지도를 만들지 못했습니다")
