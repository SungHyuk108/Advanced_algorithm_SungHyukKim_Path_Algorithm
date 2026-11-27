"""실험 CSV를 요약표와 그래프로 만든다.

사용 예 (저장소 맨 위 폴더에서)
  python -m src.plot                                  # results/results.csv → results/figures/
  python -m src.plot --csv results/quick.csv --out results/quick_figures

만드는 것
  summary.csv / summary.md : 조건 × 크기 × 알고리즘별 평균 ± 표준편차
  expanded_vs_cells.png    : 칸 수에 따른 확장 칸 수 (로그-로그)
  time_vs_cells.png        : 칸 수에 따른 실행 시간 (로그-로그)
  max_open_vs_cells.png    : 칸 수에 따른 큐 최대 길이 (로그-로그)
  ratios.png               : 같은 지도에서 잰 A*/다익스트라 비율 (확장 칸 수, 시간)
  (지도 예시와 큐 모습 그림은 src/illustrate.py가 만든다)
  bfs_excess.png           : 조건 ③에서 BFS 경로 비용의 최소 대비 초과율 분포
  tradeoff.png             : 조건 ③, 가장 큰 n에서 일의 양(확장 칸 수, 시간) 대 비용 초과율

그래프 읽는 법 (요약표와 다름에 주의)
- 크기별 그래프(*_vs_cells)의 점은 지도들의 중앙값, 막대는 가운데 50%(25~75%) 범위다.
  로그 축에서는 평균 ± 표준편차 막대가 0 아래로 내려가 왜곡되므로 중앙값과 사분위를 쓴다.
- 값이 완전히 같은 알고리즘끼리는 선이 겹친다. 점을 좌우로 조금씩 밀어 그리고(x 위치는 같은 n),
  겹친 알고리즘은 칸 안에 "같은 값" 메모로 적는다.
- ratios.png는 같은 지도에서 연달아 잰 두 알고리즘의 비율이라, 실험 도중 컴퓨터 속도가
  바뀌어도 영향을 덜 받는다. 시간 비교는 이 그래프를 우선 본다.
"""
from __future__ import annotations

import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import ticker  # noqa: E402

ALGO_ORDER = ["bfs", "dijkstra", "astar", "astar_large_g"]
ALGO_LABEL = {"bfs": "BFS", "dijkstra": "Dijkstra", "astar": "A* (tie: FIFO)",
              "astar_large_g": "A* (tie: larger g)"}
ALGO_COLOR = {"bfs": "#d97706", "dijkstra": "#2563eb", "astar": "#0f766e", "astar_large_g": "#9333ea"}
ALGO_MARKER = {"bfs": "o", "dijkstra": "s", "astar": "^", "astar_large_g": "v"}
ALGO_LINE = {"bfs": "-", "dijkstra": "-", "astar": "-", "astar_large_g": "--"}
COND_ORDER = ["empty", "walls", "walls_mud"]
COND_LABEL = {"empty": "(1) empty", "walls": "(2) walls 20%", "walls_mud": "(3) walls 20% + mud 30%"}
COND_COLOR = {"empty": "#6b7280", "walls": "#2563eb", "walls_mud": "#b45309"}
COND_MARKER = {"empty": "o", "walls": "s", "walls_mud": "D"}
METRICS = ["expanded", "max_open", "time_ms", "steps", "cost", "excess_pct", "updates"]

# 겹친 선을 구분하려고 알고리즘마다 x를 조금씩 민다 (로그 축 기준 배율)
DODGE = 1.06


def load(path: Path) -> list:
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["n"] = int(r["n"])
        r["cells"] = int(r["cells"])
        for m in METRICS:
            r[m] = float(r[m])
    return rows


def summarize(rows: list) -> dict:
    """(조건, n, 알고리즘) → {지표: (평균, 표준편차, 지도 수)}"""
    groups = defaultdict(list)
    for r in rows:
        groups[(r["condition"], r["n"], r["algorithm"])].append(r)
    out = {}
    for key, rs in groups.items():
        out[key] = {}
        for m in METRICS:
            vals = [r[m] for r in rs]
            sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
            out[key][m] = (statistics.mean(vals), sd, len(vals))
    return out


def ordered(keys, order):
    return [k for k in order if k in keys] + sorted(k for k in keys if k not in order)


def quartiles(vals: list) -> tuple:
    """(25%, 중앙값, 75%). 값이 하나면 셋 다 그 값."""
    if len(vals) == 1:
        return vals[0], vals[0], vals[0]
    q1, med, q3 = statistics.quantiles(vals, n=4, method="inclusive")
    return q1, med, q3


def write_summary(summary: dict, out_dir: Path) -> None:
    def rank(k):
        c = COND_ORDER.index(k[0]) if k[0] in COND_ORDER else 99
        a = ALGO_ORDER.index(k[2]) if k[2] in ALGO_ORDER else 99
        return (c, k[1], a)
    keys = sorted(summary, key=rank)
    with (out_dir / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["condition", "n", "algorithm", "maps"] +
                   [f"{m}_{s}" for m in METRICS for s in ("mean", "std")])
        for k in keys:
            s = summary[k]
            w.writerow([*k, s["expanded"][2]] +
                       [round(v, 4) for m in METRICS for v in s[m][:2]])
    lines = ["| 조건 | n | 알고리즘 | 지도 수 | 확장 칸 수 | 큐 최대 길이 | 시간(ms) | 경로 칸 수 | 비용 초과율(%) | 갱신 |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for k in keys:
        s = summary[k]

        def ms(m, d=1):
            mean, sd, _ = s[m]
            return f"{mean:.{d}f} ± {sd:.{d}f}"
        lines.append(f"| {k[0]} | {k[1]} | {k[2]} | {s['expanded'][2]} | {ms('expanded')} | "
                     f"{ms('max_open')} | {ms('time_ms', 3)} | {ms('steps')} | {ms('excess_pct', 2)} | "
                     f"{ms('updates')} |")
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def same_value_groups(series: dict) -> list:
    """{알고리즘: (값, ...)} 에서 모든 n에서 값이 똑같은 알고리즘 묶음(2개 이상)을 찾는다."""
    groups = defaultdict(list)
    for algo, vals in series.items():
        groups[tuple(round(v, 6) for v in vals)].append(algo)
    return [g for g in groups.values() if len(g) > 1]


def plot_growth(rows: list, metric: str, ylabel: str, path: Path, note: str = "") -> None:
    """크기에 따른 지표 변화. 점 = 지도들의 중앙값, 막대 = 가운데 50% 범위."""
    by_key = defaultdict(list)
    for r in rows:
        by_key[(r["condition"], r["n"], r["algorithm"])].append(r[metric])
    conds = ordered({k[0] for k in by_key}, COND_ORDER)
    fig, axes = plt.subplots(1, len(conds), figsize=(5.2 * len(conds), 4.6), squeeze=False)
    for ax, cond in zip(axes[0], conds):
        algos = ordered({k[2] for k in by_key if k[0] == cond}, ALGO_ORDER)
        mid = (len(algos) - 1) / 2
        series = {}
        for j, algo in enumerate(algos):
            ns = sorted(k[1] for k in by_key if k[0] == cond and k[2] == algo)
            qs = [quartiles(by_key[(cond, n, algo)]) for n in ns]
            meds = [q[1] for q in qs]
            series[algo] = meds
            xs = [n * n * DODGE ** (j - mid) for n in ns]
            yerr = [[q[1] - q[0] for q in qs], [q[2] - q[1] for q in qs]]
            # BFS는 속이 빈 큰 원으로 그려, 다른 선 밑에 깔려도 테두리가 보이게 한다
            hollow = algo == "bfs"
            ax.errorbar(xs, meds, yerr=yerr, color=ALGO_COLOR.get(algo),
                        linestyle=ALGO_LINE.get(algo, "-"), marker=ALGO_MARKER.get(algo, "o"),
                        markersize=8 if hollow else 5.5,
                        markerfacecolor="none" if hollow else ALGO_COLOR.get(algo),
                        markeredgewidth=1.6 if hollow else 1.0,
                        capsize=3, linewidth=1.4, label=ALGO_LABEL.get(algo, algo),
                        zorder=3 if hollow else 2)
        same = same_value_groups(series)
        if same:
            text = "\n".join("same values: " + " = ".join(ALGO_LABEL[a] for a in g) for g in same)
            ax.text(0.98, 0.03, text, transform=ax.transAxes, ha="right", va="bottom", fontsize=8,
                    bbox={"boxstyle": "round,pad=0.3", "facecolor": "white", "edgecolor": "#9ca3af"})
        ax.set_xscale("log")
        ax.set_yscale("log")
        ns_all = sorted({k[1] for k in by_key if k[0] == cond})
        ax.set_xticks([n * n for n in ns_all], [f"{n}x{n}\n({n * n:,})" for n in ns_all])
        ax.xaxis.set_minor_locator(ticker.NullLocator())
        # y축: 10의 거듭제곱만 쓰면 눈금이 1~2개뿐이라 1·2·5 단위로 눈금을 찍고 보통 숫자로 쓴다
        ax.yaxis.set_major_locator(ticker.LogLocator(base=10, subs=(1, 2, 5)))
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:,.10g}"))
        ax.yaxis.set_minor_locator(ticker.NullLocator())
        ax.set_title(COND_LABEL.get(cond, cond))
        ax.set_xlabel("map size n x n (cells)")
        ax.set_ylabel(ylabel)
        ax.grid(True, which="major", alpha=0.3)
    axes[0][0].legend(fontsize=8, loc="upper left")
    caption = "dot = median over maps, bar = middle 50% of maps (condition (1) has one map)"
    if note:
        caption += "\n" + note
    fig.text(0.5, 0.005, caption, ha="center", va="bottom", fontsize=8.5, color="#374151")
    fig.tight_layout(rect=(0, 0.06 if note else 0.04, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def per_map_ratios(rows: list, num: str, den: str, metric: str) -> dict:
    """같은 지도(조건, n, 시드)에서 num/den 비율. → {(조건, n): [지도마다 비율]}"""
    by_map = defaultdict(dict)
    for r in rows:
        by_map[(r["condition"], r["n"], r["seed"])][r["algorithm"]] = r[metric]
    out = defaultdict(list)
    for (cond, n, _), algos in by_map.items():
        if num in algos and den in algos and algos[den] > 0:
            out[(cond, n)].append(algos[num] / algos[den])
    return out


def plot_ratios(rows: list, path: Path) -> None:
    """A*와 다익스트라를 같은 지도에서 맞대결한 비율 두 가지 (확장 칸 수, 시간).
    "A*가 다익스트라보다 빠르다"는 통념을 확인하는 그래프다. 1보다 작으면 A*가 덜 일하거나 더 빠르다."""
    panels = [
        ("astar", "dijkstra", "expanded", "A* / Dijkstra: expanded cells",
         "below 1 = A* searches fewer cells"),
        ("astar", "dijkstra", "time_ms", "A* / Dijkstra: running time",
         "below 1 = A* is faster"),
    ]
    algos_present = {r["algorithm"] for r in rows}
    panels = [p for p in panels if p[0] in algos_present and p[1] in algos_present]
    if not panels:
        return
    fig, axes = plt.subplots(1, len(panels), figsize=(5.2 * len(panels), 4.4), squeeze=False)
    for ax, (num, den, metric, title, hint) in zip(axes[0], panels):
        ratios = per_map_ratios(rows, num, den, metric)
        conds = ordered({k[0] for k in ratios}, COND_ORDER)
        ns_all = sorted({k[1] for k in ratios})
        for j, cond in enumerate(conds):
            ns = sorted(n for c, n in ratios if c == cond)
            qs = [quartiles(ratios[(cond, n)]) for n in ns]
            xs = [ns_all.index(n) + (j - (len(conds) - 1) / 2) * 0.08 for n in ns]
            ax.errorbar(xs, [q[1] for q in qs],
                        yerr=[[q[1] - q[0] for q in qs], [q[2] - q[1] for q in qs]],
                        color=COND_COLOR.get(cond), marker=COND_MARKER.get(cond, "o"),
                        capsize=3, linewidth=1.4, markersize=5.5, label=COND_LABEL.get(cond, cond))
        ax.axhline(1.0, color="#111827", linewidth=1, linestyle=":")
        ax.set_xticks(range(len(ns_all)), [f"{n}x{n}" for n in ns_all])
        ax.set_xlabel("map size")
        ax.set_ylabel("ratio (same map)")
        # 안내 문구는 제목 둘째 줄에 둔다 (그래프 안에 두면 선과 겹친다)
        ax.set_title(f"{title}\n({hint})", fontsize=10.5)
        ax.grid(True, axis="y", alpha=0.3)
    # 범례는 그래프 밖 아래에 한 줄로 둔다
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), fontsize=8.5,
               bbox_to_anchor=(0.5, 0.045), frameon=False)
    fig.text(0.5, 0.005, "each map: both algorithms run back to back on the same map; "
             "dot = median ratio over maps, bar = middle 50% (condition (1) has one map)",
             ha="center", va="bottom", fontsize=8.5, color="#374151")
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_bfs_excess(rows: list, path: Path) -> None:
    data = [r for r in rows if r["condition"] == "walls_mud" and r["algorithm"] == "bfs"]
    if not data:
        return
    ns = sorted({r["n"] for r in data})
    groups = [[r["excess_pct"] for r in data if r["n"] == n] for n in ns]
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    ax.boxplot(groups, showmeans=True,
               meanprops={"marker": "D", "markerfacecolor": "white", "markeredgecolor": "#111827"})
    # 평균 숫자는 아래쪽 빈 곳에 적는다 (위에 두면 이상값 점과 겹친다)
    for i, g in enumerate(groups, start=1):
        ax.text(i, 3, f"mean {statistics.mean(g):.0f}%", ha="center", fontsize=8.5)
    ax.set_xticks(range(1, len(ns) + 1), [f"{n}x{n}" for n in ns])
    ax.set_xlabel("map size")
    ax.set_ylabel("BFS path cost over optimum (%)")
    ax.set_title("(3) walls + mud: how much more BFS's path costs")
    ax.set_ylim(0, max(max(g) for g in groups) + 8)
    ax.grid(True, axis="y", alpha=0.3)
    fig.text(0.5, 0.005, "box = middle 50% of maps, line = median, diamond = mean, "
             "whiskers = rest of maps, circles = outliers",
             ha="center", va="bottom", fontsize=8, color="#374151")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_tradeoff(rows: list, path: Path) -> None:
    """조건 ③, 가장 큰 n. 왼쪽은 일의 양을 확장 칸 수로, 오른쪽은 실제 시간으로 본다."""
    data = [r for r in rows if r["condition"] == "walls_mud"]
    if not data:
        return
    n = max(r["n"] for r in data)
    data = [r for r in data if r["n"] == n]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))
    panels = [("expanded", "expanded cells (work)"), ("time_ms", "running time (ms, median of 5 runs)")]
    # 다익스트라를 맨 나중에, 테두리 있는 큰 사각형으로 그려 A* 점들에 묻히지 않게 한다
    draw_order = [a for a in ["bfs", "astar_large_g", "astar", "dijkstra"]
                  if any(r["algorithm"] == a for r in data)]
    for ax, (metric, xlabel) in zip(axes, panels):
        for z, algo in enumerate(draw_order):
            pts = [r for r in data if r["algorithm"] == algo]
            is_dij = algo == "dijkstra"
            ax.scatter([r[metric] for r in pts], [r["excess_pct"] for r in pts],
                       s=38 if is_dij else 22, marker=ALGO_MARKER.get(algo, "o"), alpha=0.8,
                       color=ALGO_COLOR.get(algo), edgecolors="white" if is_dij else "none",
                       linewidths=0.6, zorder=2 + z, label=ALGO_LABEL.get(algo, algo))
        ax.set_xlabel(xlabel)
        ax.set_ylabel("path cost over optimum (%)")
        ax.grid(True, alpha=0.3)
    axes[0].set_title("work vs. path cost")
    axes[1].set_title("time vs. path cost")
    handles, labels = axes[0].get_legend_handles_labels()
    order = [labels.index(ALGO_LABEL[a]) for a in ALGO_ORDER if ALGO_LABEL[a] in labels]
    axes[0].legend([handles[i] for i in order], [labels[i] for i in order], fontsize=8, loc="center left")
    fig.suptitle(f"(3) walls + mud, {n}x{n}: one dot = one map. "
                 "Lower = cheaper path, left = less work / faster", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="실험 결과 요약과 그래프")
    p.add_argument("--csv", type=Path, default=Path("results/results.csv"))
    p.add_argument("--out", type=Path, default=Path("results/figures"))
    a = p.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    rows = load(a.csv)
    write_summary(summarize(rows), a.out)
    plot_growth(rows, "expanded", "expanded cells", a.out / "expanded_vs_cells.png")
    plot_growth(rows, "time_ms", "time (ms, median of 5 runs)", a.out / "time_vs_cells.png",
                note="absolute times depend on the machine's speed during the run; "
                     "compare algorithms with ratios.png")
    plot_growth(rows, "max_open", "max queue size (cells)", a.out / "max_open_vs_cells.png")
    plot_ratios(rows, a.out / "ratios.png")
    plot_bfs_excess(rows, a.out / "bfs_excess.png")
    plot_tradeoff(rows, a.out / "tradeoff.png")
    print(f"요약표와 그래프 저장: {a.out}")


if __name__ == "__main__":
    main()
