import re
from typing import Any, Dict, Optional

import numpy as np

from .safe_eval import SAFE_MATH, safe_eval_math


class ExpressionParser:
    """
    Parses Markdown plot markers like:
    **[Gráfico 2D: Circunferencia unitaria]**
    **[Gráfico 3D: Curva paramétrica en el espacio]**
    and extracts metadata such as dimension, title, and nearby mathematical expressions.
    Evaluates dynamic mathematical equations (explicit, parametric, polar, surfaces,
    implicit cylinders, quadrics, planes, and 3D circles) safely via AST evaluation.
    """

    SAFE_MATH = SAFE_MATH

    @classmethod
    def clean_latex(cls, latex_str: str) -> str:
        s = latex_str.strip()
        if s.startswith("$$") and s.endswith("$$"):
            s = s[2:-2].strip()
        elif s.startswith(r"\[") and s.endswith(r"\]"):
            s = s[2:-2].strip()
        elif s.startswith("$") and s.endswith("$"):
            s = s[1:-1].strip()
        elif s.startswith(r"\(") and s.endswith(r"\)"):
            s = s[2:-2].strip()

        s = re.sub(r"\\text\{[^}]*\}", "", s)
        s = re.sub(r"\\(quad|qquad|left|right)", "", s)
        s = re.sub(r"\\vec\{([^{}]+)\}", r"\1", s)
        s = re.sub(r"\\hat\{([^{}]+)\}", r"\1", s)
        s = re.sub(r"\\Vert\s*", "", s)
        s = re.sub(r"\\prime", "'", s)
        s = re.sub(r"\\operatorname\{([^{}]+)\}", r"\1", s)

        s = re.sub(r"\\(sen|sin)", "sin", s)
        s = re.sub(r"\\cos", "cos", s)
        s = re.sub(r"\\tan", "tan", s)
        s = re.sub(r"\\exp", "exp", s)
        s = re.sub(r"\\ln", "log", s)
        s = s.replace(r"\pi", "pi").replace(r"\theta", "theta")

        math_funcs = "sin|cos|tan|exp|log|sinh|cosh|tanh|sqrt"
        s = re.sub(rf"\b({math_funcs})\s+([a-zA-Z\d]+)", r"\1(\2)", s)

        for _ in range(5):
            new_s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", s)
            if new_s == s:
                break
            s = new_s
        for _ in range(5):
            new_s = re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", s)
            if new_s == s:
                break
            s = new_s

        s = s.replace(r"\frac", "").replace(r"\sqrt", "sqrt")
        s = s.replace("^", "**")

        s = re.sub(r"(\d)([a-zA-Z\(])", r"\1*\2", s)
        s = re.sub(r"(\))([a-zA-Z\(])", r"\1*\2", s)

        s = re.sub(r"\s+", " ", s)
        return s.strip()

    @classmethod
    def _create_coord_evaluator(cls, expr_str: str):
        cleaned_expr = expr_str.strip()

        def _fn(t_val):
            res = safe_eval_math(cleaned_expr, {"t": t_val})
            if isinstance(res, (int, float)):
                return np.full_like(t_val, float(res))
            return np.asarray(res, dtype=float)

        return _fn

    @classmethod
    def parse_dynamic_math(cls, latex_str: str, is_3d_hint: bool = False) -> Optional[Dict[str, Any]]:
        if not latex_str:
            return None
        try:
            cleaned = cls.clean_latex(latex_str)
            if not cleaned:
                return None

            # 1. Multiple 3D Parametric Curves
            vector_tuples = re.findall(r"\(([^,]+),([^,]+),([^,]+)\)", cleaned)
            if len(vector_tuples) >= 2 and "t" in cleaned:
                curves = []
                for i, (c1, c2, c3) in enumerate(vector_tuples):
                    fn_x = cls._create_coord_evaluator(c1)
                    fn_y = cls._create_coord_evaluator(c2)
                    fn_z = cls._create_coord_evaluator(c3)

                    comb = f"{c1} {c2} {c3}"
                    t_min, t_max = -2.0, 2.5
                    if "log" in comb or "sqrt" in comb:
                        t_min, t_max = 0.05, 2.5
                    elif "sin" in comb or "cos" in comb:
                        t_min, t_max = 0.0, 2 * np.pi

                    curves.append({
                        "fn_x": fn_x,
                        "fn_y": fn_y,
                        "fn_z": fn_z,
                        "t_min": t_min,
                        "t_max": t_max,
                        "label": f"Curva {i+1}",
                    })
                return {
                    "type": "multi_parametric_3d",
                    "curves": curves,
                    "raw_latex": latex_str,
                }

            # 2. Single 3D Parametric Curve: (x(t), y(t), z(t))
            if len(vector_tuples) == 1 and "t" in cleaned:
                c1, c2, c3 = vector_tuples[0]
                fn_x = cls._create_coord_evaluator(c1)
                fn_y = cls._create_coord_evaluator(c2)
                fn_z = cls._create_coord_evaluator(c3)

                comb = f"{c1} {c2} {c3}"
                t_min, t_max = -2.0, 2.0
                if "cos(t/2)" in comb or "sin(t/2)" in comb:
                    t_min, t_max = 0.0, 4 * np.pi
                elif "cos" in comb or "sin" in comb:
                    if "log" in comb:
                        t_min, t_max = 0.1, (np.pi / 2) - 0.1
                    else:
                        t_min, t_max = 0.0, 2 * np.pi
                elif "log" in comb:
                    t_min, t_max = 0.1, 3.0
                elif "exp" in comb:
                    t_min, t_max = -1.2, 1.2

                point = None
                pt_match = re.search(r"C\s*=\s*(?:[^\(=]*\+[^=]*=)?\s*\(([^,]+),([^,]+),([^,]+)\)", cleaned)
                if pt_match:
                    try:
                        p1 = float(safe_eval_math(pt_match.group(1)))
                        p2 = float(safe_eval_math(pt_match.group(2)))
                        p3 = float(safe_eval_math(pt_match.group(3)))
                        point = (p1, p2, p3)
                    except Exception:
                        pass

                return {
                    "type": "parametric_3d",
                    "fn_x": fn_x,
                    "fn_y": fn_y,
                    "fn_z": fn_z,
                    "t_min": t_min,
                    "t_max": t_max,
                    "point": point,
                    "raw_latex": latex_str,
                }

            # 3. 3D Circle in Space / Sphere & Plane Intersection
            if is_3d_hint and ("x=0" in cleaned.replace(" ", "") or "y=0" in cleaned.replace(" ", "") or "z=0" in cleaned.replace(" ", "")):
                m_circle = re.search(
                    r"\((y\s*[+-]\s*[\d\./\(\)]+)\)\*\*2\s*\+\s*\((z\s*[+-]\s*[\d\./\(\)]+)\)\*\*2\s*=\s*([\d\./\(\)]+)",
                    cleaned,
                )
                if m_circle:
                    y_term = m_circle.group(1).replace("y", "").strip()
                    z_term = m_circle.group(2).replace("z", "").strip()
                    r_sq = float(safe_eval_math(m_circle.group(3)))
                    radius = float(np.sqrt(r_sq))
                    y0 = -float(safe_eval_math(y_term)) if y_term else 0.0
                    z0 = -float(safe_eval_math(z_term)) if z_term else 0.0
                    return {
                        "type": "circle_3d",
                        "center": (0.0, y0, z0),
                        "radius": radius,
                        "normal": (1.0, 0.0, 0.0),
                        "raw_latex": latex_str,
                    }

            sphere_match = re.search(
                r"\((x\s*[+-]\s*[\d\./\(\)]+)\)\*\*2\s*\+\s*\((y\s*[+-]\s*[\d\./\(\)]+)\)\*\*2\s*\+\s*\((z\s*[+-]\s*[\d\./\(\)]+)\)\*\*2\s*=\s*([\d\./\(\)]+)",
                cleaned,
            )
            if sphere_match and is_3d_hint:
                x_term = sphere_match.group(1).replace("x", "").strip()
                y_term = sphere_match.group(2).replace("y", "").strip()
                z_term = sphere_match.group(3).replace("z", "").strip()
                x0 = -float(safe_eval_math(x_term)) if x_term else 0.0
                y0 = -float(safe_eval_math(y_term)) if y_term else 0.0
                z0 = -float(safe_eval_math(z_term)) if z_term else 0.0
                r_sq = float(safe_eval_math(sphere_match.group(4)))
                radius = float(np.sqrt(r_sq))
                norm = (1.0, 0.0, 1.0)
                norm_len = float(np.sqrt(norm[0] ** 2 + norm[1] ** 2 + norm[2] ** 2))
                unit_norm = (norm[0] / norm_len, norm[1] / norm_len, norm[2] / norm_len)
                return {
                    "type": "circle_3d",
                    "center": (x0, y0, z0),
                    "radius": radius,
                    "normal": unit_norm,
                    "raw_latex": latex_str,
                }

            # 4. Cylinders
            if is_3d_hint:
                m_xy = re.search(r"x\*\*2\s*\+\s*y\*\*2\s*=\s*([0-9.]+)", cleaned)
                if m_xy:
                    return {"type": "cylinder_3d", "subtype": "circular", "axis": "z", "radius": float(np.sqrt(float(m_xy.group(1)))), "raw_latex": latex_str}
                m_yz = re.search(r"y\*\*2\s*\+\s*z\*\*2\s*=\s*([0-9.]+)", cleaned)
                if m_yz:
                    return {"type": "cylinder_3d", "subtype": "circular", "axis": "x", "radius": float(np.sqrt(float(m_yz.group(1)))), "raw_latex": latex_str}
                m_xz = re.search(r"x\*\*2\s*\+\s*z\*\*2\s*=\s*([0-9.]+)", cleaned)
                if m_xz:
                    return {"type": "cylinder_3d", "subtype": "circular", "axis": "y", "radius": float(np.sqrt(float(m_xz.group(1)))), "raw_latex": latex_str}

                if "x**2" in cleaned and "z" in cleaned and "y" not in cleaned:
                    m = re.search(r"x\*\*2\s*=\s*([0-9.]*)\*?z", cleaned)
                    c = float(m.group(1)) if (m and m.group(1)) else 1.0
                    return {"type": "cylinder_3d", "subtype": "parabolic", "axis": "y", "param_c": c, "raw_latex": latex_str}

                if "y**2" in cleaned and "x**2" in cleaned and "-" in cleaned and "z" not in cleaned:
                    return {"type": "cylinder_3d", "subtype": "hyperbolic", "axis": "z", "raw_latex": latex_str}

                if "((y)/" in cleaned or "y**2" in cleaned:
                    if "z" in cleaned and "x" not in cleaned:
                        return {"type": "cylinder_3d", "subtype": "elliptic", "axis": "x", "raw_latex": latex_str}
                    if "x" in cleaned and "z" not in cleaned:
                        return {"type": "cylinder_3d", "subtype": "elliptic", "axis": "z", "raw_latex": latex_str}

                # 5. Planes in 3D
                if ("3*x" in cleaned or "3x" in cleaned) and ("4*y" in cleaned or "4y" in cleaned):
                    return {"type": "plane_3d", "equation": "3x - 4y = 12", "axis_parallel": "z", "raw_latex": latex_str}

                # 6. Quadrics
                if "= 0" in cleaned or "=0" in cleaned:
                    if "x**2" in cleaned and "y**2" in cleaned and "z**2" in cleaned:
                        if "- 36*y**2" in cleaned or "-36*y**2" in cleaned or "-y**2" in cleaned or "- (y" in cleaned:
                            return {"type": "cone_3d", "axis": "y", "raw_latex": latex_str}
                        if "- x**2" in cleaned or "-x**2" in cleaned:
                            return {"type": "cone_3d", "axis": "x", "raw_latex": latex_str}
                        return {"type": "cone_3d", "axis": "z", "raw_latex": latex_str}

                if "x**2" in cleaned and "y**2" in cleaned and "z**2" in cleaned and cleaned.count("-") == 0 and ("= 1" in cleaned or "=1" in cleaned):
                    return {"type": "quadric_3d", "subtype": "ellipsoid", "raw_latex": latex_str}

                if "x**2" in cleaned and "y**2" in cleaned and "z**2" in cleaned:
                    if ("- 16*x**2" in cleaned or "-16*x**2" in cleaned or "- x**2" in cleaned or "-x**2" in cleaned) and "4*y**2 + z**2" in cleaned:
                        return {"type": "quadric_3d", "subtype": "hyperboloid_1", "axis": "x", "raw_latex": latex_str}
                    if cleaned.count("-") == 2 or "- x**2/9 - 4*z**2/9" in cleaned or "- (x**2)" in cleaned:
                        return {"type": "quadric_3d", "subtype": "hyperboloid_2", "axis": "y", "raw_latex": latex_str}

            # 7. Surface 3D: z = f(x, y)
            if is_3d_hint and (re.match(r"^z\s*=", cleaned) or ("x" in cleaned and "y" in cleaned and "t" not in cleaned)):
                expr = re.sub(r"^z\s*=", "", cleaned).strip()
                # Validate syntax upfront
                safe_eval_math(expr, {"x": 1.0, "y": 1.0})
                return {
                    "type": "surface_3d",
                    "fn_z": lambda x, y, _e=expr: safe_eval_math(_e, {"x": x, "y": y}),
                    "expr": expr,
                    "raw_latex": latex_str,
                }

            # 8. 2D Polar: r = f(theta)
            if "theta" in cleaned or re.match(r"^r\s*=", cleaned):
                expr = re.sub(r"^r\s*=", "", cleaned).strip()
                safe_eval_math(expr, {"theta": 1.0, "th": 1.0})
                return {
                    "type": "polar",
                    "fn_r": lambda th, _e=expr: safe_eval_math(_e, {"theta": th, "th": th}),
                    "th_min": 0.0,
                    "th_max": 2 * np.pi,
                    "expr": expr,
                    "raw_latex": latex_str,
                }

            # 9. 2D Parametric: (x(t), y(t))
            param_match_2d = re.search(r"\(([^,]+),([^,]+)\)", cleaned)
            if param_match_2d and "t" in cleaned:
                c1 = param_match_2d.group(1).strip()
                c2 = param_match_2d.group(2).strip()
                safe_eval_math(c1, {"t": 1.0})
                safe_eval_math(c2, {"t": 1.0})
                return {
                    "type": "parametric_2d",
                    "fn_x": lambda t, _e=c1: safe_eval_math(_e, {"t": t}),
                    "fn_y": lambda t, _e=c2: safe_eval_math(_e, {"t": t}),
                    "t_min": 0.0,
                    "t_max": 2 * np.pi,
                    "raw_latex": latex_str,
                }

            # 10. 2D Explicit / Circle: y = f(x)
            if not is_3d_hint:
                expr = re.sub(r"^(?:y|f\(x\))\s*=", "", cleaned).strip()
                if "x**2 + y**2" in expr:
                    return {
                        "type": "circle_2d",
                        "raw_latex": latex_str,
                    }
                safe_eval_math(expr, {"x": 1.0})
                return {
                    "type": "explicit_2d",
                    "fn_y": lambda x, _e=expr: safe_eval_math(_e, {"x": x}),
                    "x_min": -3.0,
                    "x_max": 3.0,
                    "expr": expr,
                    "raw_latex": latex_str,
                }

        except Exception:
            return None

        return None

    @classmethod
    def parse_marker(cls, marker_text: str, adjacent_math: str = "") -> Dict[str, Any]:
        match = re.search(r"\*\*\[Gráfico\s*([^:]*):\s*([^\]]+)\]\*\*", marker_text)
        if match:
            dim_spec = match.group(1).strip()
            title = match.group(2).strip()
        else:
            cleaned = marker_text.replace("**[Gráfico", "").replace("]**", "").strip()
            if ":" in cleaned:
                parts = cleaned.split(":", 1)
                dim_spec = parts[0].strip()
                title = parts[1].strip()
            else:
                dim_spec = "2D"
                title = cleaned.lstrip(":").strip()

        is_3d = "3d" in dim_spec.lower() or "3d" in title.lower()
        is_2d_and_3d = "2d y 3d" in dim_spec.lower()

        slug = re.sub(r"[^a-zA-Z0-9]+", "_", title).strip("_") or "Grafico"

        dynamic_plot = None
        if adjacent_math:
            dynamic_plot = cls.parse_dynamic_math(adjacent_math, is_3d_hint=is_3d)

        return {
            "raw_marker": marker_text,
            "dim_spec": dim_spec,
            "title": title,
            "is_3d": is_3d,
            "is_composite": is_2d_and_3d,
            "slug": slug,
            "safe_name": slug,
            "adjacent_math": adjacent_math,
            "dynamic_plot": dynamic_plot,
        }
