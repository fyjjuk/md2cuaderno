import json
import os
import re
from dataclasses import dataclass
from typing import Dict, Any

from .paths import CALIBRATION_DIR, FONTS_DIR, PROFILES_DIR, resolve_resource_path

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?$")


def _safe_hex(value: Any, default: str) -> str:
    if isinstance(value, str) and _HEX_COLOR_RE.match(value.strip()):
        return value.strip()
    return default


# ─────────────────────────────────────────────────────────────────
# NoiseConfig — Configuración del motor de ruido físico de tinta
# ─────────────────────────────────────────────────────────────────
@dataclass
class NoiseConfig:
    """Parámetros de simulación de ruido físico de bolígrafo sobre papel.
    Cuando enabled=False, el InkNoiseEngine JS queda completamente inactivo."""
    enabled: bool = True
    intensity: str = "medium"       # "off" | "low" | "medium" | "high" | "custom"
    seed: int = 42
    # Presión / opacidad
    pressure_enabled: bool = True
    opacity_min: float = 0.82
    opacity_max: float = 1.0
    weight_jitter: float = 0.08    # fracción de variación en font-weight (0–1)
    # Jitter de pulso (en px para translate, em para letter-spacing)
    pulse_enabled: bool = True
    v_jitter_min: float = -0.6
    v_jitter_max: float = 0.6
    h_jitter_min: float = -0.3
    h_jitter_max: float = 0.3
    ls_min: float = -0.015         # letter-spacing extra mínimo en em
    ls_max: float = 0.025
    # Textura SVG (feTurbulence + feDisplacementMap)
    texture_enabled: bool = True
    turbulence_freq: float = 0.65
    turbulence_octaves: int = 3
    displacement_scale: float = 0.9
    # Micro-rotación individual de glifos
    rotation_enabled: bool = True
    max_rotation_deg: float = 0.4
    # Exenciones (evita perturbar elementos estructurales)
    katex_exempt: bool = True
    blockquote_exempt: bool = False


@dataclass
class MoldConfig:
    page_index: int
    top_mm: float
    bottom_mm: float
    left_mm: float
    right_mm: float
    row_height_mm: float
    col_width_mm: float
    grid_width_mm: float
    grid_height_mm: float
    num_rows: int
    num_cols: int


class NotebookProfile:
    def __init__(self, profile_path: str = "resources/profiles/justus_2caras.json"):
        resolved = resolve_resource_path(profile_path, fallback_dirs=(PROFILES_DIR,))
        if not resolved.exists():
            fallback = resolve_resource_path("paper_profile.json", fallback_dirs=(PROFILES_DIR,))
            if fallback.exists():
                resolved = fallback
            else:
                raise FileNotFoundError(f"Profile file not found: {profile_path}")

        self.profile_path: str = str(resolved)
        with open(resolved, "r", encoding="utf-8") as f:
            self.raw_data = json.load(f)

        hw = self.raw_data.get("hardware_calibration", {})
        self.scale_x: float = max(0.5, min(2.0, float(hw.get("scale_x", 1.0))))
        self.scale_y: float = max(0.5, min(2.0, float(hw.get("scale_y", 1.0))))
        self.px_per_mm_x: float = float(hw.get("pixels_per_mm_x", 11.83))
        self.px_per_mm_y: float = float(hw.get("pixels_per_mm_y", 11.84))
        self.offset_x_mm: float = float(hw.get("print_offset_mm", {}).get("x", 0.0))
        self.offset_y_mm: float = float(hw.get("print_offset_mm", {}).get("y", 0.0))
        self.min_margin_mm: float = float(hw.get("printer_min_non_printable_margin_mm", 4.0))

        color_match = self.raw_data.get("colorimetry", {}).get("best_match", {})
        self.ink_blue_hex: str = _safe_hex(color_match.get("blue", {}).get("ink_blue_hex"), "#1e3a8a")
        self.ink_red_hex: str = _safe_hex(color_match.get("red", {}).get("ink_red_hex"), "#dc2626")
        self.ink_black_hex: str = _safe_hex(color_match.get("black", {}).get("ink_black_hex"), "#111827")
        self.ink_green_hex: str = _safe_hex(color_match.get("green", {}).get("ink_green_hex"), "#15803d")

        self.molds: Dict[str, MoldConfig] = {}
        for mold_id, data in self.raw_data.get("page_molds", {}).items():
            self.molds[mold_id] = MoldConfig(
                page_index=int(data.get("page_index", 1)),
                top_mm=float(data.get("top_mm", 28.0)),
                bottom_mm=float(data.get("bottom_mm", 12.0)),
                left_mm=float(data.get("left_mm", 15.0)),
                right_mm=float(data.get("right_mm", 15.0)),
                row_height_mm=float(data.get("row_height_mm", 6.04)),
                col_width_mm=float(data.get("col_width_mm", 5.90)),
                grid_width_mm=float(data.get("grid_width_mm", 177.0)),
                grid_height_mm=float(data.get("grid_height_mm", 272.0)),
                num_rows=int(data.get("num_rows", 45)),
                num_cols=int(data.get("num_cols", 30)),
            )

        typo = self.raw_data.get("typography", {})
        self.font_name: str = typo.get("handwriting_font", "Reenie Beanie")
        raw_font = typo.get("local_font_paths", {}).get("regular", "resources/fonts/ReenieBeanie-Regular.ttf")
        raw_fallback = typo.get("local_font_paths", {}).get("caveat", "resources/fonts/Caveat-VariableFont_wght.ttf")
        self.font_path: str = str(resolve_resource_path(raw_font, fallback_dirs=(FONTS_DIR,)))
        self.fallback_font_path: str = str(resolve_resource_path(raw_fallback, fallback_dirs=(FONTS_DIR,)))

        # Cargar configuración de ruido físico (opcional, compatibilidad hacia atrás garantizada)
        noise_raw = self.raw_data.get("handwriting_noise", {})
        self.noise: NoiseConfig = self._load_noise_config(noise_raw)

        # Resolve model_pdf relative to project root or calibracion/
        raw_model = self.raw_data.get("model_pdf", "calibracion/Modelo de 4 paginas.pdf")
        resolved_model = resolve_resource_path(raw_model, fallback_dirs=(CALIBRATION_DIR,))
        self.model_pdf: str = str(resolved_model) if resolved_model.exists() else raw_model

        if self.molds:
            first_mold = next(iter(self.molds.values()))
            self.row_height_mm: float = first_mold.row_height_mm
            self.col_width_mm: float = first_mold.col_width_mm
        else:
            self.row_height_mm: float = 6.02
            self.col_width_mm: float = 6.00

    def get_mold(self, page_number: int) -> MoldConfig:
        if not self.molds:
            return MoldConfig(1, 28.0, 12.0, 15.0, 15.0, 6.02, 6.00, 180.0, 257.0, 42, 30)
        num_molds = max(1, len(self.molds))
        mold_idx = ((page_number - 1) % num_molds) + 1
        mold_key = f"molde_{mold_idx}"
        return self.molds.get(mold_key, next(iter(self.molds.values())))

    # ─────────────────────────────────────────────────────────────
    # Métodos de carga y normalización de NoiseConfig
    # ─────────────────────────────────────────────────────────────

    _NOISE_PRESETS = {
        "off":    dict(opacity_min=1.0,  opacity_max=1.0,  v_jitter_max=0.0,  turbulence_freq=0.0,  max_rotation_deg=0.0),
        "low":    dict(opacity_min=0.90, opacity_max=1.0,  v_jitter_max=0.3,  turbulence_freq=0.4,  max_rotation_deg=0.2),
        "medium": dict(opacity_min=0.82, opacity_max=1.0,  v_jitter_max=0.6,  turbulence_freq=0.65, max_rotation_deg=0.4),
        "high":   dict(opacity_min=0.70, opacity_max=1.0,  v_jitter_max=1.0,  turbulence_freq=0.9,  max_rotation_deg=0.7),
    }

    def set_noise_intensity(self, intensity: str) -> NoiseConfig:
        """Public API to override handwriting noise intensity ('off'|'low'|'medium'|'high')."""
        if intensity == "off":
            self.noise.enabled = False
            self.noise = self._apply_intensity_preset(self.noise, "off")
        else:
            if intensity not in self._NOISE_PRESETS:
                raise ValueError(f"Invalid noise intensity '{intensity}'. Valid: {', '.join(self._NOISE_PRESETS)}")
            self.noise.enabled = True
            self.noise = self._apply_intensity_preset(self.noise, intensity)
        return self.noise

    def _apply_intensity_preset(self, noise: NoiseConfig, intensity: str) -> NoiseConfig:
        """Sobrescribe los parámetros de noise con el preset de intensidad indicado."""
        preset = self._NOISE_PRESETS.get(intensity, self._NOISE_PRESETS["medium"])
        noise.intensity = intensity
        noise.opacity_min = preset["opacity_min"]
        noise.opacity_max = preset["opacity_max"]
        v = preset["v_jitter_max"]
        noise.v_jitter_min = -v
        noise.v_jitter_max = v
        noise.h_jitter_min = -v / 2
        noise.h_jitter_max = v / 2
        noise.turbulence_freq = preset["turbulence_freq"]
        noise.max_rotation_deg = preset["max_rotation_deg"]
        if intensity == "off":
            noise.enabled = False
        return noise

    def _load_noise_config(self, raw: dict) -> NoiseConfig:
        """Carga y normaliza la configuración de ruido físico del perfil JSON.
        Si el bloque está ausente o enabled=false, devuelve NoiseConfig inactivo."""
        if not raw or not raw.get("enabled", False):
            return NoiseConfig(enabled=False)

        intensity = raw.get("intensity", "medium")
        preset = self._NOISE_PRESETS.get(intensity, self._NOISE_PRESETS["medium"])

        pv = raw.get("pressure_variation", {})
        omin, omax = pv.get("opacity_range", [preset["opacity_min"], preset["opacity_max"]])

        pj = raw.get("pulse_jitter", {})
        v_def = preset["v_jitter_max"]
        v_min, v_max = pj.get("vertical_px_range", [-v_def, v_def])
        h_min, h_max = pj.get("horizontal_px_range", [-v_def / 2, v_def / 2])
        ls_min, ls_max = pj.get("letter_spacing_em_range", [-0.015, 0.025])

        it = raw.get("ink_texture", {})
        gr = raw.get("glyph_rotation", {})

        return NoiseConfig(
            enabled=True,
            intensity=intensity,
            seed=int(raw.get("seed", 42)),
            pressure_enabled=bool(pv.get("enabled", True)),
            opacity_min=float(omin),
            opacity_max=float(omax),
            weight_jitter=float(pv.get("weight_jitter", 0.08)),
            pulse_enabled=bool(pj.get("enabled", True)),
            v_jitter_min=float(v_min),
            v_jitter_max=float(v_max),
            h_jitter_min=float(h_min),
            h_jitter_max=float(h_max),
            ls_min=float(ls_min),
            ls_max=float(ls_max),
            texture_enabled=bool(it.get("enabled", True)),
            turbulence_freq=float(it.get("turbulence_base_freq", preset["turbulence_freq"])),
            turbulence_octaves=int(it.get("turbulence_octaves", 3)),
            displacement_scale=float(it.get("displacement_scale", 0.9)),
            rotation_enabled=bool(gr.get("enabled", True)),
            max_rotation_deg=float(gr.get("max_deg", preset["max_rotation_deg"])),
            katex_exempt=bool(raw.get("katex_exempt", True)),
            blockquote_exempt=bool(raw.get("blockquote_exempt", False)),
        )
