from .base import BasePlotEngine
from .notebook_engine import NotebookPlotEngine
from .xkcd_engine import XKCDPlotEngine
from .clean_engine import CleanPlotEngine

ENGINES = {
    "notebook": NotebookPlotEngine,
    "xkcd": XKCDPlotEngine,
    "clean": CleanPlotEngine,
}


def create_plot_engine(engine_name: str, profile) -> BasePlotEngine:
    """Factory that builds a plot engine configured from a NotebookProfile."""
    key = (engine_name or "notebook").lower()
    if key not in ENGINES:
        raise ValueError(f"Unknown plot engine '{engine_name}'. Valid options: {', '.join(ENGINES)}")

    kwargs = {
        "font_path": profile.font_path,
        "ink_color": profile.ink_blue_hex,
        "red_color": profile.ink_red_hex,
    }
    if key == "notebook":
        kwargs["green_color"] = profile.ink_green_hex
    return ENGINES[key](**kwargs)


__all__ = [
    "BasePlotEngine",
    "NotebookPlotEngine",
    "XKCDPlotEngine",
    "CleanPlotEngine",
    "ENGINES",
    "create_plot_engine",
]
