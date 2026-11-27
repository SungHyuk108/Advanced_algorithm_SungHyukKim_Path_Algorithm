"""그림: 휴리스틱마다 "덜 살펴본 정도"와 "비용 손해"를 한 점으로 (지도 종류별 한 칸).

가로 = 같은 지도에서 h0(다익스트라) 대비 확장 칸 수 비율의 중앙값 (막대 = 가운데 50%)
세로 = 최소 비용 대비 초과율의 평균
칸 안의 표 = 같은 지도에서 h0 대비 확장 칸 수 · 시간 비율의 중앙값
"""
from __future__ import annotations

import statistics
from collections import defaultdict

import matplotlib.pyplot as plt

from .heuristics import ORDER
from .style import H_COLOR, H_LABEL, H_MARKER, TERRAIN_LABEL


def ratios_to_h0(rows: list, metric: str) -> dict:
    """{(지형, 휴리스틱): [지도마다 h0 대비 비율]}"""
    base = {(r["terrain"], r["n"], r["seed"]): float(r[metric]) for r in rows if r["heuristic"] == "h0"}
    out = defaultdict(list)
    for r in rows:
        b = base[(r["terrain"], r["n"], r["seed"])]
        out[(r["terrain"], r["heuristic"])].append(float(r[metric]) / b)
    return out


def plot_tradeoff(rows: list, path) -> None:
    n = max(int(r["n"]) for r in rows)
    rows = [r for r in rows if int(r["n"]) == n]
    exp, tim = ratios_to_h0(rows, "expanded"), ratios_to_h0(rows, "time_ms")
    terrains = [t for t in TERRAIN_LABEL if any(r["terrain"] == t for r in rows)]
    fig, axes = plt.subplots(1, len(terrains), figsize=(6.2 * len(terrains), 4.8), squeeze=False)
    for ax, terrain in zip(axes[0], terrains):
        table = ["vs Dijkstra   cells   time"]
        for h in ORDER:
            vals = exp[(terrain, h)]
            q1, med, q3 = statistics.quantiles(vals, n=4, method="inclusive")
            excess = statistics.mean(float(r["excess_pct"]) for r in rows
                                     if r["terrain"] == terrain and r["heuristic"] == h)
            ax.errorbar([med], [excess], xerr=[[med - q1], [q3 - med]], fmt=H_MARKER[h], color=H_COLOR[h],
                        markersize=8, capsize=3, label=H_LABEL[h])
            table.append(f"{H_LABEL[h].split(' (')[0][:24]:<24} x{med:.2f}  x{statistics.median(tim[(terrain, h)]):.2f}")
        # 점 옆에 글자를 달면 겹치므로, 확장 칸 수 · 시간 비율은 칸 안의 작은 표로 적는다
        ax.text(0.97, 0.55, "\n".join(table), transform=ax.transAxes, ha="right", va="center",
                fontsize=7.5, family="monospace",
                bbox={"boxstyle": "round,pad=0.4", "facecolor": "white", "edgecolor": "#9ca3af"})
        ax.set_xlim(0, 1.12)
        ax.set_title(TERRAIN_LABEL[terrain], fontsize=10.5)
        ax.set_xlabel("expanded cells relative to Dijkstra (1 = same)")
        ax.set_ylabel("path cost over optimum (%, mean)")
        ax.grid(True, alpha=0.3)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), fontsize=8.5,
               bbox_to_anchor=(0.5, 0.0), frameon=False)
    fig.suptitle(f"Heuristics on the same maps ({n}x{n}). Left = searches less, "
                 "up = pays more than the cheapest path", fontsize=10.5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.97))
    fig.savefig(path, dpi=160)
    plt.close(fig)
