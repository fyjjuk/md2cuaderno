import os
import re
import numpy as np
import networkx as nx
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import FancyArrowPatch, Circle
from .xkcd_engine import XKCDPlotEngine


class NotebookPlotEngine(XKCDPlotEngine):
    """
    2D and 3D notebook-style plot engine.
    - 2D: Hand-drawn xkcd strokes with clean ink colors and transparent background.
    - 3D: Simple oblique/isometric 2D projection with origin-centered X (blue),
      Y (red), and Z (standard pen green) axes, arrowheads, tick marks, and
      no heavy 3D bounding box.
    """

    def __init__(
        self,
        font_path: str = "fonts/ReenieBeanie-Regular.ttf",
        ink_color: str = "#1e3a8a",
        red_color: str = "#dc2626",
        green_color: str = "#15803d",
    ):
        super().__init__(font_path=font_path, ink_color=ink_color, red_color=red_color)
        self.green_color = green_color
        if os.path.exists(font_path):
            fm.fontManager.addfont(font_path)

    @staticmethod
    def _proj(x, y, z):
        """Oblique 3D->2D projection: X horizontal, Y diagonal, Z vertical."""
        px = np.asarray(x, dtype=float) + 0.58 * np.asarray(y, dtype=float)
        py = np.asarray(z, dtype=float) + 0.42 * np.asarray(y, dtype=float)
        return px, py

    def _draw_3d_axes(self, ax, lim=3.0):
        """Draw clean X (blue), Y (red), Z (green) axes intersecting at (0,0,0)."""
        ax.set_axis_off()
        axes_spec = [
            ((-lim, 0, 0), (lim, 0, 0), self.ink_color, "x", (1, 0, 0)),
            ((0, -lim, 0), (0, lim, 0), self.red_color, "y", (0, 1, 0)),
            ((0, 0, -lim), (0, 0, lim), self.green_color, "z", (0, 0, 1)),
        ]
        for p0, p1, col, label, unit in axes_spec:
            x0, y0 = self._proj(*p0)
            x1, y1 = self._proj(*p1)
            ax.annotate(
                "", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="<|-|>", color=col, lw=1.6, mutation_scale=13),
                zorder=2,
            )
            # Tick marks along the axis
            step = max(1.0, round(lim / 3.0))
            for k in np.arange(-lim + step, lim, step):
                if abs(k) < 1e-6:
                    continue
                tk_p = (unit[0] * k, unit[1] * k, unit[2] * k)
                tx, ty = self._proj(*tk_p)
                if label == "z":
                    ax.plot([tx - 0.08, tx + 0.08], [ty, ty], color=col, lw=0.9, alpha=0.7)
                else:
                    ax.plot([tx, tx], [ty - 0.08, ty + 0.08], color=col, lw=0.9, alpha=0.7)
            # Axis label near positive arrow
            lx, ly = self._proj(p1[0] * 1.08, p1[1] * 1.08, p1[2] * 1.08)
            ax.text(lx, ly, label, color=col, fontsize=16, fontfamily=self.font_family, ha="center", va="center")

    def _render_simple_3d(self, fig, dyn: dict, title: str) -> bool:
        dtype = dyn.get("type")
        ax = fig.add_subplot(111)
        lim = float(dyn.get("lim", 3.2))

        if dtype == "parametric_3d":
            try:
                t = np.linspace(dyn.get("t_min", 0.0), dyn.get("t_max", 2 * np.pi), 220)
                x, y, z = dyn["fn_x"](t), dyn["fn_y"](t), dyn["fn_z"](t)
                valid = np.isfinite(x) & np.isfinite(y) & np.isfinite(z)
                if np.any(valid):
                    lim = max(lim, float(np.max(np.abs(np.concatenate([x[valid], y[valid], z[valid]])))) * 1.25)
                    px, py = self._proj(x[valid], y[valid], z[valid])
                    ax.plot(px, py, color=self.ink_color, lw=2.2, zorder=4)
                pt = dyn.get("point")
                if pt is not None:
                    px_p, py_p = self._proj(*pt)
                    ax.plot([px_p], [py_p], "o", color=self.red_color, ms=6, zorder=5)
                    ax.text(px_p + 0.15, py_p + 0.15, f"({pt[0]:g},{pt[1]:g},{pt[2]:g})",
                            color=self.ink_color, fontsize=11, fontfamily=self.font_family)
            except Exception:
                return False

        elif dtype == "multi_parametric_3d":
            try:
                curves = dyn.get("curves", [])
                colors = [self.red_color, self.ink_color, self.green_color]
                styles = ["-", "--", ":"]
                all_vals = []
                for idx, c in enumerate(curves):
                    t = np.linspace(c.get("t_min", -2.0), c.get("t_max", 2.0), 200)
                    x, y, z = c["fn_x"](t), c["fn_y"](t), c["fn_z"](t)
                    valid = np.isfinite(x) & np.isfinite(y) & np.isfinite(z)
                    if np.any(valid):
                        all_vals.extend([x[valid], y[valid], z[valid]])
                        px, py = self._proj(x[valid], y[valid], z[valid])
                        ax.plot(px, py, color=colors[idx % len(colors)], linestyle=styles[idx % len(styles)],
                                lw=2.0, label=c.get("label", f"Curva {idx+1}"), zorder=4)
                if all_vals:
                    lim = max(lim, float(np.max(np.abs(np.concatenate(all_vals)))) * 1.25)
                ax.legend(prop={"family": self.font_family, "size": 11}, loc="upper left", frameon=False)
            except Exception:
                return False

        elif dtype == "surface_3d":
            try:
                u = np.linspace(dyn.get("u_min", dyn.get("x_min", -2.0)), dyn.get("u_max", dyn.get("x_max", 2.0)), 14)
                v = np.linspace(dyn.get("v_min", dyn.get("y_min", -2.0)), dyn.get("v_max", dyn.get("y_max", 2.0)), 14)
                U, V = np.meshgrid(u, v)
                if "fn_x" in dyn and "fn_y" in dyn:
                    X, Y, Z = dyn["fn_x"](U, V), dyn["fn_y"](U, V), dyn["fn_z"](U, V)
                else:
                    X, Y = U, V
                    Z = dyn["fn_z"](U, V)
                valid = np.isfinite(X) & np.isfinite(Y) & np.isfinite(Z)
                if np.any(valid):
                    lim = max(lim, float(np.max(np.abs(np.concatenate([X[valid], Y[valid], Z[valid]])))) * 1.25)
                for i in range(X.shape[0]):
                    px, py = self._proj(X[i, :], Y[i, :], Z[i, :])
                    ax.plot(px, py, color=self.ink_color, lw=1.0, alpha=0.65, zorder=3)
                for j in range(X.shape[1]):
                    px, py = self._proj(X[:, j], Y[:, j], Z[:, j])
                    ax.plot(px, py, color=self.ink_color, lw=1.0, alpha=0.65, zorder=3)
            except Exception:
                return False

        elif dtype == "circle_3d":
            c = np.array(dyn.get("center", (0.0, 0.0, 0.0)), dtype=float)
            R = float(dyn.get("radius", 2.0))
            n = np.array(dyn.get("normal", (0.0, 0.0, 1.0)), dtype=float)
            n = n / (np.linalg.norm(n) or 1.0)
            ref = np.array([1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
            u_vec = np.cross(n, ref); u_vec /= np.linalg.norm(u_vec)
            v_vec = np.cross(n, u_vec)
            t = np.linspace(0, 2 * np.pi, 160)
            pts = c[:, None] + R * (u_vec[:, None] * np.cos(t) + v_vec[:, None] * np.sin(t))
            lim = max(lim, float(np.max(np.abs(pts))) * 1.3)
            px, py = self._proj(pts[0], pts[1], pts[2])
            ax.plot(px, py, color=self.red_color, lw=2.0, zorder=4)

        else:
            return False

        self._draw_3d_axes(ax, lim=lim)
        px_lim, py_lim = lim * 1.65, lim * 1.55
        ax.set_xlim(-px_lim, px_lim)
        ax.set_ylim(-py_lim, py_lim)
        ax.set_aspect("equal")
        if title:
            ax.set_title(title, color=self.red_color, fontsize=16, fontfamily=self.font_family, pad=8)
        return True

    def _render_graph(self, plot_title: str, raw_expr: str, output_path: str) -> bool:
        """Render graph:, digraph:, hasse:, or bipartite: diagrams in hand-drawn notebook style."""
        m = re.match(r'^(graph|digraph|hasse|bipartite)\s*:\s*(.+)$', raw_expr.strip(), re.IGNORECASE)
        if not m:
            return False
        kind = m.group(1).lower()
        body = m.group(2).strip()
        directed = kind == "digraph"

        v1_nodes, v2_nodes = [], []
        if kind == "bipartite" and ";" in body:
            parts = [p.strip() for p in body.split(";")]
            for p in parts[:-1]:
                if p.upper().startswith("V1="):
                    v1_nodes = [x.strip() for x in p[3:].split(",") if x.strip()]
                elif p.upper().startswith("V2="):
                    v2_nodes = [x.strip() for x in p[3:].split(",") if x.strip()]
            body = parts[-1]

        G = nx.MultiDiGraph() if directed else nx.MultiGraph()
        edges_list = []
        for token in [t.strip() for t in body.split(",") if t.strip()]:
            lbl = ""
            if ":" in token:
                edge_part, lbl = token.split(":", 1)
                lbl = lbl.strip()
            else:
                edge_part = token
            sep = "->" if "->" in edge_part else "-"
            if sep in edge_part:
                u, v = [x.strip() for x in edge_part.split(sep, 1)]
                G.add_edge(u, v, label=lbl)
                edges_list.append((u, v, lbl))
            else:
                G.add_node(edge_part.strip())

        if len(G.nodes) == 0:
            return False

        with plt.xkcd(scale=0.45, length=100, randomness=1.5):
            plt.rcParams["font.family"] = self.font_family
            plt.rcParams["font.sans-serif"] = [self.font_family, "Caveat", "sans-serif"]
            fig, ax = plt.subplots(figsize=(3.5, 2.5), dpi=160)
            ax.set_axis_off()

            if kind == "bipartite" and v1_nodes and v2_nodes:
                pos = {}
                for i, n in enumerate(v1_nodes):
                    pos[n] = np.array([-1.0, (len(v1_nodes) - 1) / 2.0 - i])
                for i, n in enumerate(v2_nodes):
                    pos[n] = np.array([1.0, (len(v2_nodes) - 1) / 2.0 - i])
            elif kind == "hasse":
                # Topological/layered layout bottom-to-top
                DG = nx.DiGraph()
                for u, v, _ in edges_list:
                    DG.add_edge(u, v)
                layers = {}
                for node in nx.topological_sort(DG) if nx.is_directed_acyclic_graph(DG) else G.nodes():
                    preds = list(DG.predecessors(node))
                    layers[node] = max([layers[p] + 1 for p in preds], default=0)
                by_layer = {}
                for n, l in layers.items():
                    by_layer.setdefault(l, []).append(n)
                pos = {}
                for l, nodes in by_layer.items():
                    for i, n in enumerate(nodes):
                        x = (i - (len(nodes) - 1) / 2.0) * 1.3
                        pos[n] = np.array([x, float(l) * 1.1])
            elif len(G.nodes) <= 5:
                pos = nx.circular_layout(G)
            else:
                pos = nx.spring_layout(G, seed=42, k=1.4)

            # Group parallel edges to assign distinct curvatures
            pair_counts = {}
            pair_seen = {}
            for u, v, _ in edges_list:
                key = (u, v) if directed else tuple(sorted((u, v)))
                pair_counts[key] = pair_counts.get(key, 0) + 1

            center = np.mean(list(pos.values()), axis=0)
            for u, v, lbl in edges_list:
                p1, p2 = pos[u], pos[v]
                if u == v:
                    # Self-loop pointing outward from graph center
                    out_vec = p1 - center
                    nrm = np.linalg.norm(out_vec)
                    out_dir = (out_vec / nrm) if nrm > 1e-6 else np.array([0.7, 0.7])
                    loop_c = p1 + out_dir * 0.28
                    circ = Circle(loop_c, 0.19, fill=False, edgecolor=self.ink_color, lw=1.7, zorder=2)
                    ax.add_patch(circ)
                    if lbl:
                        lp = loop_c + out_dir * 0.24
                        ax.text(lp[0], lp[1], lbl, color=self.red_color, fontsize=14, ha="center", va="center",
                                bbox=dict(facecolor="white", edgecolor="none", pad=0.5, alpha=0.85), zorder=6)
                    continue

                key = (u, v) if directed else tuple(sorted((u, v)))
                idx = pair_seen.get(key, 0)
                pair_seen[key] = idx + 1
                total = pair_counts[key]
                rad = 0.0 if total == 1 else (0.30 * (idx - (total - 1) / 2.0))
                arrowstyle = "-|>" if directed else "-"
                patch = FancyArrowPatch(
                    p1, p2,
                    connectionstyle=f"arc3,rad={rad}",
                    arrowstyle=arrowstyle,
                    mutation_scale=12,
                    color=self.ink_color,
                    lw=1.7,
                    shrinkA=15, shrinkB=15,
                    zorder=2,
                )
                ax.add_patch(patch)
                if lbl:
                    mid = (p1 + p2) / 2.0
                    perp = np.array([-(p2[1] - p1[1]), p2[0] - p1[0]])
                    nrm = np.linalg.norm(perp) or 1.0
                    mid = mid + (perp / nrm) * (0.16 + abs(rad) * 0.45)
                    ax.text(mid[0], mid[1], lbl, color=self.red_color, fontsize=14, ha="center", va="center",
                            bbox=dict(facecolor="white", edgecolor="none", pad=0.5, alpha=0.85), zorder=6)

            # Draw nodes
            for n, (x, y) in pos.items():
                ax.scatter([x], [y], s=680, facecolor="white", edgecolor=self.ink_color, linewidths=1.9, zorder=4)
                ax.text(x, y, str(n), color=self.ink_color, fontsize=16, ha="center", va="center", zorder=5)

            xs = [p[0] for p in pos.values()]
            ys = [p[1] for p in pos.values()]
            pad = 0.55
            ax.set_xlim(min(xs) - pad, max(xs) + pad)
            ax.set_ylim(min(ys) - pad, max(ys) + pad)
            ax.set_aspect("equal")
            if plot_title:
                ax.set_title(plot_title, color=self.red_color, fontsize=16, fontfamily=self.font_family, pad=6)
            plt.tight_layout()
            plt.savefig(output_path, format="png", dpi=160, transparent=True, bbox_inches="tight")
            plt.close(fig)
            return True

    def render(self, plot_title: str, plot_spec: dict, output_path: str) -> bool:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        raw_expr = plot_spec.get("raw_expr", "")
        if raw_expr and re.match(r'^(graph|digraph|hasse|bipartite)\s*:', raw_expr, re.IGNORECASE):
            if self._render_graph(plot_title.strip(), raw_expr, output_path):
                return True
        if not plot_spec.get("is_3d", False):
            return super().render(plot_title, plot_spec, output_path)

        with plt.xkcd(scale=0.65, length=100, randomness=2):
            plt.rcParams["font.family"] = self.font_family
            plt.rcParams["font.sans-serif"] = [self.font_family, "Caveat", "sans-serif"]
            fig = plt.figure(figsize=(4.6, 3.6), dpi=160)
            dyn = plot_spec.get("dynamic_plot")
            if dyn and self._render_simple_3d(fig, dyn, plot_title.strip()):
                plt.tight_layout()
                plt.savefig(output_path, format="png", dpi=160, transparent=True, bbox_inches="tight")
                plt.close(fig)
                return True
            plt.close(fig)

        return super().render(plot_title, plot_spec, output_path)
