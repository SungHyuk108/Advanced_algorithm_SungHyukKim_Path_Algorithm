"""비교할 휴리스틱 다섯 가지. 모두 "목표까지 남은 비용"을 어림하는 값이다.

  h0              : 0 (힌트 없음 = 다익스트라)
  euclid_min      : 직선거리 × 가장 싼 지형 비용
  manhattan_min   : 맨해튼 거리 × 가장 싼 지형 비용
  manhattan_common: 맨해튼 거리 × 가장 흔한 지형 비용 ("남은 길이 다 잔디"라는 가정)
  manhattan_avg   : 맨해튼 거리 × 지형 비용의 평균 ("지형을 아는" 힌트)

앞의 셋은 실제 남은 비용보다 절대 크지 않아 최소 비용 경로가 보장된다(admissible).
뒤의 둘은 더 싼 지형(도로)이 있으면 실제보다 클 수 있어 보장이 없다. 대신 힌트가 더 강하다.
가장 흔한 지형이 곧 가장 싼 지형이면(본 실험 ③: 잔디 1) manhattan_common도 보장된다.

시간 비교가 공정하도록 모든 힌트를 칸마다 미리 계산해 표(리스트)로 넘긴다.
그러면 탐색 중 힌트를 읽는 비용은 다섯 가지가 같고, 차이는 탐색 순서에서만 나온다.
"""
from __future__ import annotations

import math
import statistics
from collections import Counter

from ..grid import INF, Grid

ORDER = ["h0", "euclid_min", "manhattan_min", "manhattan_common", "manhattan_avg"]


def terrain_scales(grid: Grid) -> dict:
    """힌트에 곱할 지형 비용: 가장 싼 것, 가장 흔한 것, 평균."""
    costs = [c for i, c in enumerate(grid.cost) if c != INF and i != grid.start]
    return {"min": min(costs), "common": Counter(costs).most_common(1)[0][0],
            "avg": statistics.mean(costs)}


def make_heuristics(grid: Grid) -> dict:
    """{이름: (칸마다 힌트 값 리스트, 최소 비용 보장 여부)}"""
    s = terrain_scales(grid)
    gx, gy = grid.xy(grid.goal)
    man = [abs(x - gx) + abs(y - gy) for x, y in map(grid.xy, range(grid.size))]
    euc = [math.hypot(x - gx, y - gy) for x, y in map(grid.xy, range(grid.size))]
    return {
        "h0": ([0] * grid.size, True),
        "euclid_min": ([s["min"] * d for d in euc], True),
        "manhattan_min": ([s["min"] * d for d in man], True),
        "manhattan_common": ([s["common"] * d for d in man], s["common"] == s["min"]),
        "manhattan_avg": ([s["avg"] * d for d in man], False),
    }
