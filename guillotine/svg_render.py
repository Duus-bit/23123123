from __future__ import annotations

from guillotine.models import Solution

# Distinct, readable palette (not purple-on-white AI default)
_COLORS = [
    "#1f6f5b",
    "#c45c26",
    "#2c4a6e",
    "#b08900",
    "#8b3a3a",
    "#3d6b4f",
    "#6b4c9a",
    "#a65d2e",
    "#2a7a8c",
    "#7a5c3e",
    "#4a6741",
    "#9c4a6e",
]


def solution_to_svg(solution: Solution, max_width: float = 520) -> str:
    stock = solution.stock
    scale = max_width / stock.width
    svg_w = max_width
    svg_h = stock.height * scale
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w:.1f} {svg_h:.1f}" '
        f'width="{svg_w:.1f}" height="{svg_h:.1f}" role="img" '
        f'aria-label="Guillotine layout {solution.algorithm}">',
        f'<rect x="0" y="0" width="{svg_w:.1f}" height="{svg_h:.1f}" '
        f'fill="#f3efe6" stroke="#2a2a2a" stroke-width="2"/>',
    ]

    # Waste hatch background already via fill; placements on top
    for i, p in enumerate(solution.placements):
        color = _COLORS[i % len(_COLORS)]
        x = p.x * scale
        # SVG y grows downward; stock y grows upward from bottom — flip
        y = (stock.height - p.y - p.height) * scale
        w = p.width * scale
        h = p.height * scale
        label = p.piece_id
        font = max(9, min(14, min(w, h) * 0.35))
        parts.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
            f'fill="{color}" fill-opacity="0.88" stroke="#1a1a1a" stroke-width="1.2"/>'
        )
        if w > 18 and h > 14:
            parts.append(
                f'<text x="{x + w / 2:.2f}" y="{y + h / 2:.2f}" '
                f'text-anchor="middle" dominant-baseline="middle" '
                f'fill="#fff" font-family="IBM Plex Mono, ui-monospace, monospace" '
                f'font-size="{font:.1f}">{label}</text>'
            )

    # Optional cut marks (dashed)
    for cut in solution.cuts:
        if cut.axis == "x":
            x = cut.position * scale
            y1 = (stock.height - cut.y - cut.height) * scale
            y2 = (stock.height - cut.y) * scale
            parts.append(
                f'<line x1="{x:.2f}" y1="{y1:.2f}" x2="{x:.2f}" y2="{y2:.2f}" '
                f'stroke="#111" stroke-width="0.8" stroke-dasharray="4 3" opacity="0.35"/>'
            )
        else:
            y = (stock.height - cut.position) * scale
            x1 = cut.x * scale
            x2 = (cut.x + cut.width) * scale
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y:.2f}" x2="{x2:.2f}" y2="{y:.2f}" '
                f'stroke="#111" stroke-width="0.8" stroke-dasharray="4 3" opacity="0.35"/>'
            )

    parts.append("</svg>")
    return "\n".join(parts)
