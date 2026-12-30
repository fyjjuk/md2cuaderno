import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt

from .base import BasePlotEngine
from .presets import render_preset_figure


class CleanPlotEngine(BasePlotEngine):
    """
    Renders plots in a fine technical/clean hand-drawn ink style,
    exclusively using Reenie Beanie font and calibrated ink colors.
    """

    def __init__(
        self,
        font_path: str = "fonts/ReenieBeanie-Regular.ttf",
        ink_color: str = "#1e3a8a",
        red_color: str = "#dc2626",
        green_color: str = "#15803d",
    ):
        super().__init__(font_path, ink_color, red_color)
        if os.path.exists(font_path):
            fm.fontManager.addfont(font_path)
        self.font_family = "Reenie Beanie"
        self.green_color = green_color
        self.grid_color = "#cbd5e1"

    def _style_3d_axes(self, fig):
        """Make 3D panes transparent and color X (blue), Y (red), Z (green) axes."""
        for ax in fig.get_axes():
            if not hasattr(ax, "zaxis"):
                continue
            for axis, col in (
                (ax.xaxis, self.ink_color),
                (ax.yaxis, self.red_color),
                (ax.zaxis, self.green_color),
            ):
                axis.pane.fill = False
                axis.pane.set_edgecolor((0, 0, 0, 0))
                axis.line.set_color(col)
                axis.line.set_linewidth(1.5)
                axis._axinfo["grid"]["color"] = (0.75, 0.80, 0.88, 0.28)
                axis._axinfo["grid"]["linestyle"] = "--"
                axis._axinfo["tick"]["color"] = col
            ax.tick_params(axis="x", colors=self.ink_color, labelsize=9)
            ax.tick_params(axis="y", colors=self.red_color, labelsize=9)
            ax.tick_params(axis="z", colors=self.green_color, labelsize=9)
            if not ax.get_xlabel():
                ax.set_xlabel("x", color=self.ink_color, fontsize=12)
            if not ax.get_ylabel():
                ax.set_ylabel("y", color=self.red_color, fontsize=12)
            if not ax.get_zlabel():
                ax.set_zlabel("z", color=self.green_color, fontsize=12)

    def _setup_2d(self, ax, title=""):
        ax.spines["left"].set_position("zero")
        ax.spines["bottom"].set_position("zero")
        ax.spines["right"].set_color("none")
        ax.spines["top"].set_color("none")
        ax.spines["left"].set_color(self.ink_color)
        ax.spines["bottom"].set_color(self.ink_color)
        ax.xaxis.set_ticks_position("bottom")
        ax.yaxis.set_ticks_position("left")
        ax.tick_params(colors=self.ink_color, labelsize=14)
        ax.grid(True, linestyle=":", alpha=0.6, color=self.grid_color)
        if title:
            ax.set_title(title, color=self.red_color, fontsize=18, fontfamily=self.font_family, pad=10)

    def render(self, plot_title: str, plot_spec: dict, output_path: str) -> bool:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        plt.rcParams["font.family"] = self.font_family
        plt.rcParams["font.sans-serif"] = [self.font_family, "Caveat", "sans-serif"]

        fig = plt.figure(figsize=(4.8, 3.2), dpi=150)
        name = plot_title.strip()

        dyn = plot_spec.get("dynamic_plot")
        if dyn and self._render_dynamic(fig, dyn, name):
            self._style_3d_axes(fig)
            plt.tight_layout()
            plt.savefig(output_path, format="png", dpi=150, transparent=True, bbox_inches="tight")
            plt.close(fig)
            return True
        fig.clf()

        render_preset_figure(self, fig, name, is_3d=bool(plot_spec.get("is_3d")))
        self._style_3d_axes(fig)
        plt.tight_layout()
        plt.savefig(output_path, format="png", dpi=150, transparent=True, bbox_inches="tight")
        plt.close(fig)
        return True
