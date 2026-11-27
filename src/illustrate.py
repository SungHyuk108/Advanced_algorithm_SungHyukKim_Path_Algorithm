"""설명용 그림 두 장. 측정이 아니라 "실험이 어떻게 생겼나"를 보여 주는 그림이다.

사용 예 (저장소 맨 위 폴더에서)
  python -m src.illustrate                 # → results/figures/

만드는 것
  map_examples.png   : 지도 조건 3종(25x25, seed 0)과 BFS · 다익스트라 경로
  queue_snapshot.png : 큐가 가장 길었던 순간의 모습 (50x50, seed 0). 확장 끝난 칸과 큐에서 기다리는 칸

큐 모습을 찍으려면 탐색 도중의 상태가 필요하다. src/algorithms.py에 기록 코드를 넣으면
시간 측정에 영향을 주므로, 여기서는 같은 규칙으로 다시 구현한 '관찰용' 탐색을 쓴다.
관찰용 탐색이 실험용 탐색과 같은 값(확장 칸 수, 큐 최대 길이, 갱신 횟수)을 내는지
그림을 그리기 전에 매번 확인한다 (tests/test_algorithms.py에도 같은 검사가 있다).
"""
from __future__ import annotations

import argparse
import heapq
from collections import deque
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

from .algorithms import ALGORITHMS, bfs, dijkstra  # noqa: E402
from .grid import INF, Grid, make_grid  # noqa: E402

COND_LABEL = {"empty": "(1) empty", "walls": "(2) walls 20%", "walls_mud": "(3) walls 20% + mud 30%"}


# ---------------------------------------------------------------- 관찰용 탐색
def watch_bfs(grid: Grid) -> dict:
    """bfs()와 같은 규칙. 큐가 가장 길어진 순간의 (확장 끝난 칸, 큐에 있는 칸)을 기록한다."""
    seen = [False] * grid.size
    seen[grid.start] = True
    done = [False] * grid.size
    queue = deque([grid.start])
    expanded, max_open, snap = 0, 1, None
    while queue:
        c = queue.popleft()
        done[c] = True
        expanded += 1
        if c == grid.goal:
            break
        for nb in grid.neighbors(c):
            if not seen[nb]:
                seen[nb] = True
                queue.append(nb)
        if len(queue) > max_open:
            max_open = len(queue)
            snap = (done[:], set(queue))
    return {"expanded": expanded, "max_open": max_open, "updates": 0, "snap": snap}


def watch_best_first(grid: Grid, w: float, tie: str) -> dict:
    """algorithms._best_first()와 같은 규칙 (다익스트라는 w = 0)."""
    size = grid.size
    g = [INF] * size
    closed = [False] * size
    in_open = [False] * size
    heap: list = []
    seq = 0

    def key_of(i: int) -> float:
        return g[i] + w * grid.manhattan(i) if w else g[i]

    def push(i: int) -> None:
        nonlocal seq
        heapq.heappush(heap, (key_of(i), -g[i] if tie == "large_g" else 0, seq, i))
        seq += 1

    g[grid.start] = 0
    push(grid.start)
    in_open[grid.start] = True
    open_count = max_open = 1
    expanded = updates = 0
    snap = None
    while heap:
        key, _, _, c = heapq.heappop(heap)
        if closed[c] or key != key_of(c):
            continue
        in_open[c] = False
        open_count -= 1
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
            g[nb] = cand
            if closed[nb]:
                closed[nb] = False
            if not in_open[nb]:
                in_open[nb] = True
                open_count += 1
            push(nb)
        if open_count > max_open:
            max_open = open_count
            snap = (closed[:], {i for i in range(size) if in_open[i]})
    return {"expanded": expanded, "max_open": max_open, "updates": updates, "snap": snap}


WATCHERS = {
    "bfs": watch_bfs,
    "dijkstra": lambda grid: watch_best_first(grid, 0, "fifo"),
    "astar": lambda grid: watch_best_first(grid, 1.0, "fifo"),
    "astar_large_g": lambda grid: watch_best_first(grid, 1.0, "large_g"),
}


def check_same_as_experiment(grid: Grid, name: str, watched: dict) -> None:
    """관찰용 탐색이 실험용 탐색과 같은 값을 내는지 확인한다."""
    r = ALGORITHMS[name](grid)
    got = (watched["expanded"], watched["max_open"], watched["updates"])
    want = (r.expanded, r.max_open, r.updates)
    if got != want:
        raise RuntimeError(f"{name}: 관찰용 탐색 {got}이 실험용 탐색 {want}과 다릅니다")


# ---------------------------------------------------------------- 그림
def cell_image(grid: Grid) -> list:
    """0 잔디, 1 진흙, 2 벽"""
    n = grid.width
    img = [[0] * n for _ in range(grid.height)]
    for i, c in enumerate(grid.cost):
        x, y = grid.xy(i)
        img[y][x] = 2 if c == INF else (1 if c > 1 else 0)
    return img


def plot_map_examples(path: Path, n: int = 25, seed: int = 0) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 5.9))
    cmap = ListedColormap(["#f3f4f6", "#c08a4a", "#1f2937"])
    for ax, cond in zip(axes, ["empty", "walls", "walls_mud"]):
        grid = make_grid(n, cond, seed)
        ax.imshow(cell_image(grid), cmap=cmap, vmin=0, vmax=2, interpolation="nearest")
        for r, color, lw, ls, name in [(bfs(grid), "#ea580c", 3.2, "-", "BFS"),
                                       (dijkstra(grid), "#2563eb", 2.0, "--", "Dijkstra / A*")]:
            ax.plot([grid.xy(i)[0] for i in r.path], [grid.xy(i)[1] for i in r.path],
                    color=color, linewidth=lw, linestyle=ls, label=f"{name}: {r.steps} moves, cost {r.cost}")
        ax.plot(0, 0, "o", color="#16a34a", markersize=9)
        ax.plot(n - 1, n - 1, "*", color="#dc2626", markersize=15)
        ax.set_title(COND_LABEL[cond], fontsize=12)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.01), fontsize=9, frameon=False)
    fig.suptitle(f"Example maps ({n}x{n}, seed {seed}): light = grass (cost 1), brown = mud (cost 5), "
                 "black = wall, green dot = start, red star = goal", fontsize=10.5, y=0.98)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.87, bottom=0.17, wspace=0.08)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_queue_snapshot(path: Path, n: int = 50, seed: int = 0) -> None:
    rows = ["walls", "walls_mud"]
    algos = [("bfs", "BFS"), ("dijkstra", "Dijkstra"), ("astar", "A* (tie: FIFO)")]
    # 0 잔디, 1 진흙, 2 벽, 3 확장 끝, 4 큐에서 기다림
    cmap = ListedColormap(["#ffffff", "#ead7bd", "#1f2937", "#9ec5fe", "#ea580c"])
    fig, axes = plt.subplots(2, 3, figsize=(13, 10.4))
    for r, cond in enumerate(rows):
        grid = make_grid(n, cond, seed)
        base = cell_image(grid)
        for c, (name, label) in enumerate(algos):
            watched = WATCHERS[name](grid)
            check_same_as_experiment(grid, name, watched)
            done, waiting = watched["snap"]
            img = [row[:] for row in base]
            for i in range(grid.size):
                x, y = grid.xy(i)
                if done[i]:
                    img[y][x] = 3
                if i in waiting:
                    img[y][x] = 4
            ax = axes[r][c]
            ax.imshow(img, cmap=cmap, vmin=0, vmax=4, interpolation="nearest")
            ax.plot(0, 0, "o", color="#16a34a", markersize=7)
            ax.plot(n - 1, n - 1, "*", color="#dc2626", markersize=13)
            ax.set_title(f"{COND_LABEL[cond]}\n{label}: queue {len(waiting)} cells, done {sum(done)} cells",
                         fontsize=10.5)
            ax.set_xticks([])
            ax.set_yticks([])
    fig.suptitle(f"Moment of the LONGEST queue ({n}x{n}, seed {seed}).  orange = waiting in queue, "
                 "blue = already expanded, black = wall, tan = mud", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96), h_pad=3.0)
    fig.savefig(path, dpi=140)
    plt.close(fig)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="설명용 그림 (지도 예시, 큐 모습)")
    p.add_argument("--out", type=Path, default=Path("results/figures"))
    a = p.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    plot_map_examples(a.out / "map_examples.png")
    plot_queue_snapshot(a.out / "queue_snapshot.png")
    print(f"설명용 그림 저장: {a.out}")


if __name__ == "__main__":
    main()
