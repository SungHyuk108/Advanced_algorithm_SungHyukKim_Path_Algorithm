"""보너스 그래프 공통 이름 · 색."""
H_LABEL = {
    "h0": "h = 0 (Dijkstra)",
    "euclid_min": "Euclidean x cheapest",
    "manhattan_min": "Manhattan x cheapest",
    "manhattan_common": "Manhattan x most common",
    "manhattan_avg": "Manhattan x average",
}
H_COLOR = {"h0": "#2563eb", "euclid_min": "#0891b2", "manhattan_min": "#0f766e",
           "manhattan_common": "#d97706", "manhattan_avg": "#dc2626"}
H_MARKER = {"h0": "s", "euclid_min": "o", "manhattan_min": "^", "manhattan_common": "D", "manhattan_avg": "v"}
TERRAIN_LABEL = {"mud": "(3) walls + mud  (2 terrain types)",
                 "varied": "varied terrain  (road, grass, bush, mud, swamp)"}
