"""그림: 지형이 다양한 지도 한 장에서 휴리스틱마다 어디까지 살펴봤는지 (확장한 칸) 와 찾은 경로."""
from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

from ..grid import INF
from .heuristics import make_heuristics
from .search import astar_with
from .style import H_LABEL
from .terrain import TERRAIN_COST, make_varied_grid

SHOW = ["h0", "manhattan_min", "manhattan_common", "manhattan_avg"]
# 지형 색: 도로, 잔디, 수풀, 진흙, 늪, 벽
LEVELS = [TERRAIN_COST[k] for k in ("road", "grass", "bush", "mud", "swamp")]
CMAP = ListedColormap(["#9ca3af", "#d9f2c4", "#86c06c", "#b98a56", "#5b8fb9", "#111827"])


def terrain_image(grid) -> list:
    img = [[0] * grid.width for _ in range(grid.height)]
    for i, c in enumerate(grid.cost):
        x, y = grid.xy(i)
        img[y][x] = 5 if c == INF else LEVELS.index(c)
    return img


def plot_map(path, n: int = 40, seed: int = 0) -> None:
    grid = make_varied_grid(n, seed)
    heuristics = make_heuristics(grid)
    fig, axes = plt.subplots(1, len(SHOW), figsize=(4.2 * len(SHOW), 4.9))
    for ax, name in zip(axes, SHOW):
        r = astar_with(grid, heuristics[name][0])
        ax.imshow(terrain_image(grid), cmap=CMAP, vmin=0, vmax=5, interpolation="nearest")
        mask = [[1.0 if r.closed[y * n + x] else float("nan") for x in range(n)] for y in range(n)]
        ax.imshow(mask, cmap=ListedColormap(["#ef4444"]), alpha=0.35, interpolation="nearest")
        ax.plot([grid.xy(i)[0] for i in r.path], [grid.xy(i)[1] for i in r.path], color="#111827", lw=2)
        ax.set_title(f"{H_LABEL[name]}\nexpanded {r.expanded}, cost {r.cost}", fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle(f"Varied terrain ({n}x{n}, seed {seed}). gray = road 1, light green = grass 2, green = bush 3, "
                 "brown = mud 6, blue = swamp 10, black = wall.  red tint = expanded cells, line = path",
                 fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path, dpi=140)
    plt.close(fig)
