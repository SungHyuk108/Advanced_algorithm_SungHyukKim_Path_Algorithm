"""휴리스틱을 바꿔 끼울 수 있는 A*.

src/algorithms.py의 A*와 같은 규칙이다 (키 = g + h, 동점이면 먼저 들어온 칸, 낡은 항목은 건너뜀).
다른 점은 h를 칸마다 미리 계산한 리스트로 받는다는 것 하나다.
h가 실제 남은 비용보다 클 수 있으면 이미 확장한 칸에 더 싼 길이 나중에 보일 수 있어서,
그때는 그 칸을 다시 큐에 넣는다 (algorithms.py도 같은 처리를 한다).
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from ..grid import INF, Grid


@dataclass
class HeuristicResult:
    cost: int
    steps: int
    expanded: int        # 큐에서 꺼내 확장한 칸 수 (목표 포함)
    updates: int         # 이미 적힌 g가 더 작아진 횟수
    path: list = field(repr=False)
    closed: list = field(repr=False)   # 끝났을 때 확장이 끝난 칸 표시 (그림용)


def astar_with(grid: Grid, h: list) -> HeuristicResult:
    g = [INF] * grid.size
    parent = [-1] * grid.size
    closed = [False] * grid.size
    g[grid.start] = 0
    heap = [(h[grid.start], 0, grid.start)]
    seq = expanded = updates = 0
    while heap:
        key, _, c = heapq.heappop(heap)
        if closed[c] or key != g[c] + h[c]:
            continue                          # 낡은 항목
        closed[c] = True
        expanded += 1
        if c == grid.goal:
            break
        for nb in grid.neighbors(c):
            cand = g[c] + grid.cost[nb]
            if cand >= g[nb]:
                continue
            if g[nb] != INF:
                updates += 1
            g[nb], parent[nb] = cand, c
            closed[nb] = False                # 확장이 끝난 칸이라도 더 싼 길이면 다시 본다
            seq += 1
            heapq.heappush(heap, (cand + h[nb], seq, nb))
    path, k = [], grid.goal
    while k != -1:
        path.append(k)
        k = parent[k]
    path.reverse()
    return HeuristicResult(grid.path_cost(path), len(path) - 1, expanded, updates, path, closed)
