"""All physical lengths are millimetres. Only display coordinates may change."""

from math import isfinite, sqrt

import plotly.graph_objects as go

VIEWS = {
    "Isometric": (1.3, -1.65, 1.15),
    "Top": (0, 0, 2),
    "Front": (0, -2, 0),
    "Right": (2, 0, 0),
    "Bottom": (0, 0, -2),
}
FACES = list(
    zip(
        (0, 2, 1),
        (0, 3, 2),
        (4, 5, 6),
        (4, 6, 7),
        (0, 1, 5),
        (0, 5, 4),
        (1, 2, 6),
        (1, 6, 5),
        (2, 3, 7),
        (2, 7, 6),
        (3, 0, 4),
        (3, 4, 7),
    )
)


def reference(ghz, er, h):
    """Same assumptions and speed of light as generate_dataset.py."""
    half_wave = 150 / ghz
    w = half_wave * sqrt(2 / (er + 1))
    eff = (er + 1) / 2 + (er - 1) / (2 * sqrt(1 + 12 * h / w))
    delta = 0.412 * h * (eff + 0.3) * (w / h + 0.264) / ((eff - 0.258) * (w / h + 0.8))
    length = half_wave / sqrt(eff) - 2 * delta
    return w, length, w + 6 * h, length + 6 * h


def inspect_design(
    dims,
    h,
    t,
    view="Isometric",
    separation=0,
    scale=1,
    measures=True,
    transparent=False,
    reset=0,
):
    w, length, gw, gl = dims
    if not all(isfinite(v) and v > 0 for v in (*dims, h, t)) or w > gw or length >= gl:
        raise ValueError("Check dimensions. The patch must fit with room for the feed.")
    fig = go.Figure()
    span = max(gw, gl)
    gap = separation * span / 400
    x, y = (gw - w) / 2, (gl - length) / 2
    fw = 0.08 * w

    def solid(name, color, left, front, bottom, width, depth, thickness, opacity=1):
        z = bottom * scale
        fig.add_trace(
            go.Mesh3d(
                name=name,
                showlegend=True,
                color=color,
                opacity=opacity,
                x=[left, left + width, left + width, left] * 2,
                y=[front, front, front + depth, front + depth] * 2,
                z=[z] * 4 + [z + thickness * scale] * 4,
                i=FACES[0],
                j=FACES[1],
                k=FACES[2],
                flatshading=True,
                lighting=dict(
                    ambient=0.64, diffuse=0.76, specular=0.35, roughness=0.48
                ),
                hovertemplate=(
                    f"<b>{name}</b><br>{width:.2f} × {depth:.2f} mm"
                    f"<br>Thickness {thickness:g} mm<extra></extra>"
                ),
            )
        )

    solid("Ground", "#B86D40", 0, 0, -t - gap / scale, gw, gl, t)
    solid("Substrate", "#16846D", 0, 0, 0, gw, gl, h, 0.42 if transparent else 1)
    solid("Patch", "#E69956", x, y, h + gap / scale, w, length, t)
    solid("Feed (illustrative)", "#E69956", (gw - fw) / 2, 0, h + gap / scale, fw, y, t)

    def ruler(label, a, b, tick):
        points = [a, b, (None,) * 3]
        for end in (a, b):
            points.extend(
                tuple(v + sign * d * span * 0.012 for v, d in zip(end, tick))
                for sign in (-1, 1)
            )
            points.append((None,) * 3)
        xs, ys, zs = zip(*points)
        fig.add_scatter3d(
            x=xs,
            y=ys,
            z=zs,
            mode="lines",
            hoverinfo="skip",
            showlegend=False,
            line=dict(color="#79E5FF", width=4),
        )
        cx, cy, cz = [(u + v) / 2 for u, v in zip(a, b)]
        fig.layout.scene.annotations += (
            dict(
                x=cx,
                y=cy,
                z=cz,
                text=label,
                showarrow=False,
                font=dict(color="#BFF5FF", size=12),
                bgcolor="#11273C",
            ),
        )

    if measures:
        m = 0.075 * span
        top = (h + t) * scale + gap + 0.003 * span
        if view in ("Isometric", "Top"):
            ruler(f"W {w:.2f} mm", (x, gl - y, top), (x + w, gl - y, top), (0, 1, 0))
            ruler(f"L {length:.2f} mm", (x, y, top), (x, y + length, top), (1, 0, 0))
        if view in ("Top", "Bottom", "Isometric"):
            ruler(f"Wg {gw:.2f} mm", (0, -m, 0), (gw, -m, 0), (0, 1, 0))
            ruler(f"Lg {gl:.2f} mm", (gw + m, 0, 0), (gw + m, gl, 0), (1, 0, 0))
        else:
            ruler(f"h {h:g} mm", (gw + m, -m, 0), (gw + m, -m, h * scale), (1, 1, 0))

    axis = dict(visible=False)
    fig.update_layout(
        height=510,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="#0B1626",
        legend=dict(orientation="h", font=dict(color="#DCEAF7")),
        scene=dict(
            aspectmode="data",
            bgcolor="#0B1626",
            uirevision=f"{view}-{reset}",
            xaxis=axis,
            yaxis=axis,
            zaxis=axis,
            camera=dict(
                eye=dict(zip("xyz", VIEWS[view])),
                up=(
                    dict(x=0, y=1, z=0)
                    if view in ("Top", "Bottom")
                    else dict(x=0, y=0, z=1)
                ),
                projection=dict(
                    type="perspective" if view == "Isometric" else "orthographic"
                ),
            ),
        ),
    )
    return fig
