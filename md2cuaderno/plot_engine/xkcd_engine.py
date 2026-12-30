import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt

from .base import BasePlotEngine
from .presets import render_preset_figure


class XKCDPlotEngine(BasePlotEngine):
    """
    Renders plots in a hand-drawn sketch style using matplotlib's xkcd mode,
    exclusively using Reenie Beanie font and calibrated ink colors.
    """

    def __init__(
        self,
        font_path: str = "fonts/ReenieBeanie-Regular.ttf",
        ink_color: str = "#1e3a8a",
        red_color: str = "#dc2626",
    ):
        super().__init__(font_path, ink_color, red_color)
        if os.path.exists(font_path):
            fm.fontManager.addfont(font_path)
        self.font_family = "Reenie Beanie"
        self.green_color = "#15803d"
        self.grid_color = "#cbd5e1"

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
        ax.grid(True, linestyle="-", alpha=0.35, color=self.grid_color)
        if title:
            ax.set_title(title, color=self.red_color, fontsize=18, fontfamily=self.font_family, pad=10)

    def render(self, plot_title: str, plot_spec: dict, output_path: str) -> bool:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        is_3d = plot_spec.get("is_3d", False)

        # 3D plots are rendered without xkcd distortion to guarantee crisp wireframes and clean ticks
        if is_3d:
            from .clean_engine import CleanPlotEngine

            clean_eng = CleanPlotEngine(
                font_path=self.font_path,
                ink_color=self.ink_color,
                red_color=self.red_color,
                green_color=self.green_color,
            )
            return clean_eng.render(plot_title, plot_spec, output_path)

        with plt.xkcd(scale=0.75, length=100, randomness=2):
            plt.rcParams["font.family"] = self.font_family
            plt.rcParams["font.sans-serif"] = [self.font_family, "Caveat", "sans-serif"]

            fig = plt.figure(figsize=(4.8, 3.2), dpi=150)
            name = plot_title.strip()

            dyn = plot_spec.get("dynamic_plot")
            if dyn and self._render_dynamic(fig, dyn, name):
                plt.tight_layout()
                plt.savefig(output_path, format="png", dpi=150, transparent=True, bbox_inches="tight")
                plt.close(fig)
                return True
            fig.clf()

            render_preset_figure(self, fig, name, is_3d=False)
            plt.tight_layout()
            plt.savefig(output_path, format="png", dpi=150, transparent=True, bbox_inches="tight")
            plt.close(fig)
            return True
