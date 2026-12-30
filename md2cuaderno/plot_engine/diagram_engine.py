"""Hand-drawn diagram renderers for discrete-math graphs and physics circuits."""

import os
import re
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import networkx as nx


def _setup_font(font_path: str):
    if font_path and os.path.exists(font_path):
        try:
            fm.fontManager.addfont(font_path)
            return fm.FontProperties(fname=font_path)
        except Exception:
            pass
    return None


def _parse_block_meta(body: str) -> Tuple[Dict[str, Any], List[str]]:
    """Splits `key: value` header lines from diagram body lines."""
    meta: Dict[str, Any] = {}
    lines: List[str] = []
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^(title|layout|directed|width|align|seed)\s*:", line, re.IGNORECASE):
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
        else:
            lines.append(line)
    return meta, lines


def render_graph_block(
    body: str,
    output_path: str,
    font_path: str = "resources/fonts/ReenieBeanie-Regular.ttf",
    ink_color: str = "#1e3a8a",
    red_color: str = "#dc2626",
    green_color: str = "#15803d",
    use_cache: bool = True,
) -> Tuple[Dict[str, Any], str]:
    """Renders a ```graph / ```grafo block using NetworkX in notebook xkcd style.

    Edge weights are returned in ``meta['_table_rows']`` so they can be rendered
    as a clean, legible notebook table beside the graph instead of tiny inline text.
    """
    meta, lines = _parse_block_meta(body)
    is_directed = str(meta.get("directed", "")).lower() in ("true", "1", "yes")
    if not is_directed and any("->" in ln for ln in lines):
        is_directed = True

    G = nx.DiGraph() if is_directed else nx.Graph()
    table_rows: List[Tuple[str, str]] = []

    for line in lines:
        if "->" in line:
            lhs, rhs = line.split("->", 1)
            weight = ""
            if ":" in rhs:
                rhs, weight = rhs.split(":", 1)
            u, v = lhs.strip(), rhs.strip()
            if u and v:
                G.add_edge(u, v)
                if weight.strip():
                    table_rows.append((f"{u} → {v}", weight.strip()))
        elif "--" in line:
            lhs, rhs = line.split("--", 1)
            weight = ""
            if ":" in rhs:
                rhs, weight = rhs.split(":", 1)
            u, v = lhs.strip(), rhs.strip()
            if u and v:
                G.add_edge(u, v)
                if weight.strip():
                    table_rows.append((f"{u} — {v}", weight.strip()))
        else:
            G.add_node(line.strip())

    meta["_table_headers"] = ("Arista", "Peso")
    meta["_table_rows"] = table_rows

    if use_cache and os.path.exists(output_path):
        return meta, output_path

    if len(G.nodes) == 0:
        G.add_edge("A", "B")

    layout_name = str(meta.get("layout", "spring")).lower()
    seed_raw = str(meta.get("seed", "42"))
    seed = int(seed_raw) if seed_raw.isdigit() else 42
    if layout_name == "circular":
        pos = nx.circular_layout(G)
    elif layout_name == "shell":
        pos = nx.shell_layout(G)
    elif layout_name == "kamada_kawai":
        pos = nx.kamada_kawai_layout(G)
    else:
        pos = nx.spring_layout(G, seed=seed, k=1.2)

    fp = _setup_font(font_path)

    with plt.xkcd(scale=0.55, length=85, randomness=1.4):
        fig, ax = plt.subplots(figsize=(4.2, 3.0), dpi=180)
        fig.patch.set_alpha(0.0)
        ax.set_facecolor("none")

        nx.draw_networkx_nodes(
            G,
            pos,
            ax=ax,
            node_color="#ffffff",
            edgecolors=ink_color,
            linewidths=2.0,
            node_size=950,
        )
        nx.draw_networkx_edges(
            G,
            pos,
            ax=ax,
            edge_color=ink_color,
            width=1.8,
            arrows=is_directed,
            arrowsize=16,
            arrowstyle="-|>",
            node_size=950,
            connectionstyle="arc3,rad=0.08" if is_directed else "arc3,rad=0.0",
        )
        label_kwargs: Dict[str, Any] = {"font_size": 22, "font_color": ink_color}
        if fp is not None:
            label_kwargs["font_family"] = fp.get_name()
        nx.draw_networkx_labels(G, pos, ax=ax, **label_kwargs)

        ax.axis("off")
        ax.margins(0.20)
        plt.tight_layout(pad=0.3)
        fig.savefig(output_path, transparent=True, bbox_inches="tight")
        plt.close(fig)

    return meta, output_path


def render_circuit_block(
    body: str,
    output_path: str,
    font_path: str = "resources/fonts/ReenieBeanie-Regular.ttf",
    ink_color: str = "#1e3a8a",
    red_color: str = "#dc2626",
    use_cache: bool = True,
) -> Tuple[Dict[str, Any], str]:
    """Renders a ```circuit / ```circuito block using SchemDraw in notebook style.

    Component values are returned in ``meta['_table_rows']`` so they render as a
    legible side table instead of tiny cramped labels inside the diagram.
    """
    meta, lines = _parse_block_meta(body)
    dir_tokens = {"right", "left", "up", "down"}

    parsed_items: List[Tuple[str, str, str, str]] = []
    table_rows: List[Tuple[str, str]] = []
    for line in lines:
        name = ""
        rhs = line
        if "=" in line:
            lhs, rhs = line.split("=", 1)
            name = lhs.strip()
            rhs = rhs.strip()

        tokens = rhs.split()
        if not tokens:
            continue
        comp_key = tokens[0].lower()
        direction = "right"
        rest = tokens[1:]
        if rest and rest[-1].lower() in dir_tokens:
            direction = rest.pop().lower()
        val = " ".join(rest).strip()
        parsed_items.append((name, comp_key, val, direction))
        if name and val:
            table_rows.append((name, val))
        elif val:
            table_rows.append((comp_key.capitalize(), val))

    meta["_table_headers"] = ("Componente", "Valor")
    meta["_table_rows"] = table_rows

    if use_cache and os.path.exists(output_path):
        return meta, output_path

    import schemdraw
    import schemdraw.elements as elm

    elem_map = {
        "source": elm.SourceV,
        "voltage": elm.SourceV,
        "battery": elm.Battery,
        "vac": elm.SourceSin,
        "resistor": elm.Resistor,
        "r": elm.Resistor,
        "capacitor": elm.Capacitor,
        "c": elm.Capacitor,
        "inductor": elm.Inductor,
        "l": elm.Inductor,
        "diode": elm.Diode,
        "led": elm.LED,
        "switch": elm.Switch,
        "ground": elm.Ground,
        "gnd": elm.Ground,
        "lamp": elm.Lamp,
        "ammeter": elm.MeterA,
        "voltmeter": elm.MeterV,
        "wire": elm.Line,
        "line": elm.Line,
    }

    fp = _setup_font(font_path)
    font_kwargs: Dict[str, Any] = {}
    if fp is not None:
        font_kwargs["font"] = fp.get_name()

    with plt.xkcd(scale=0.45, length=90, randomness=1.2):
        with schemdraw.Drawing(show=False, backend="matplotlib", transparent=True) as d:
            d.config(
                color=ink_color,
                lw=1.9,
                fontsize=22,
                unit=2.8,
                **font_kwargs,
            )

            for name, comp_key, val, direction in parsed_items:
                if comp_key not in elem_map:
                    continue
                comp = elem_map[comp_key]()
                if direction == "right":
                    comp = comp.right()
                elif direction == "left":
                    comp = comp.left()
                elif direction == "up":
                    comp = comp.up()
                elif direction == "down":
                    comp = comp.down()

                # Draw only the short component identifier (e.g. R1, L1, C1, V1) in large pen font;
                # full values appear in the companion side table.
                short_label = name or ""
                if short_label:
                    comp = comp.label(short_label, color=red_color, fontsize=22)
                d.add(comp)

            fig = d.draw(show=False).fig
            fig.savefig(output_path, transparent=True, bbox_inches="tight", dpi=180)
            plt.close(fig)

    return meta, output_path
