"""Shared pedagogical preset figures for 1D, 2D, and 3D plot engines."""

from __future__ import annotations

import numpy as np


def render_preset_figure(engine, fig, name: str, is_3d: bool = False) -> None:
    """Populate *fig* with a qualitative pedagogical figure matching *name*."""
    INK = engine.ink_color
    RED = engine.red_color
    GREEN = engine.green_color
    GRID = engine.grid_color

    # 1D
    if name == "Intervalo abierto":
        ax = fig.add_subplot(111)
        ax.axhline(0, color=INK, lw=1.5)
        ax.plot([1, 4], [0, 0], color=RED, lw=3)
        ax.plot(1, 0, "o", mfc="white", mec=RED, mew=2, ms=8)
        ax.plot(4, 0, "o", mfc="white", mec=RED, mew=2, ms=8)
        ax.text(1, 0.12, "a", color=INK, ha="center", fontsize=16)
        ax.text(4, 0.12, "b", color=INK, ha="center", fontsize=16)
        ax.set_xlim(0, 5)
        ax.set_ylim(-0.5, 0.5)
        ax.axis("off")
        ax.set_title("Intervalo Abierto (a, b)", color=RED, fontsize=17)

    elif name == "Intervalo cerrado":
        ax = fig.add_subplot(111)
        ax.axhline(0, color=INK, lw=1.5)
        ax.plot([1, 4], [0, 0], color=RED, lw=3)
        ax.plot(1, 0, "o", mfc=RED, mec=RED, ms=8)
        ax.plot(4, 0, "o", mfc=RED, mec=RED, ms=8)
        ax.text(1, 0.12, "a", color=INK, ha="center", fontsize=16)
        ax.text(4, 0.12, "b", color=INK, ha="center", fontsize=16)
        ax.set_xlim(0, 5)
        ax.set_ylim(-0.5, 0.5)
        ax.axis("off")
        ax.set_title("Intervalo Cerrado [a, b]", color=RED, fontsize=17)

    elif name == "Recta numérica":
        ax = fig.add_subplot(111)
        ax.axhline(0, color=INK, lw=1.5)
        for x in range(-3, 4):
            ax.plot([x, x], [-0.08, 0.08], color=INK, lw=1.2)
            ax.text(x, -0.25, str(x), color=INK, ha="center", fontsize=15)
        ax.arrow(3.5, 0, 0.5, 0, head_width=0.08, head_length=0.2, fc=INK, ec=INK)
        ax.arrow(-3.5, 0, -0.5, 0, head_width=0.08, head_length=0.2, fc=INK, ec=INK)
        ax.set_xlim(-4.5, 4.5)
        ax.set_ylim(-0.5, 0.5)
        ax.axis("off")
        ax.set_title("Recta Real $\\mathbb{R}$", color=RED, fontsize=17)

    # 2D & 3D mixed
    elif name == "Esquemas cualitativos de curvatura y torsión":
        ax1 = fig.add_subplot(121)
        engine._setup_2d(ax1, "Curvatura $\\kappa$")
        x = np.linspace(-1.5, 1.5, 100)
        ax1.plot(x, x**2, color=INK, lw=2)
        ax1.set_xlim(-2, 2)
        ax1.set_ylim(-0.5, 3)

        ax2 = fig.add_subplot(122, projection="3d")
        t = np.linspace(0, 4 * np.pi, 200)
        ax2.plot(np.cos(t), np.sin(t), t, color=RED, lw=2)
        ax2.set_title("Torsión $\\tau$ (Hélice)", color=RED, fontsize=15)
        ax2.tick_params(labelsize=11)

    elif name == "Proyección de la parábola y cilindro":
        ax = fig.add_subplot(111, projection="3d")
        u = np.linspace(-2, 2, 50)
        z = 0.5 * u**2
        ax.plot(u, u, z, color=RED, lw=2.5)
        ax.plot(u, u, 0, color=INK, linestyle="--", lw=1.5)
        ax.set_title("Proyección y cilindro parabólico", color=RED, fontsize=15)
        ax.tick_params(labelsize=11)

    # 2D specific
    elif "Circunferencia unitaria" in name:
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, "Circunferencia Unitaria $x^2 + y^2 = 1$")
        t = np.linspace(0, 2 * np.pi, 200)
        ax.plot(np.cos(t), np.sin(t), color=INK, lw=2)
        ax.set_aspect("equal", "box")
        ax.set_xlim(-1.5, 1.5)
        ax.set_ylim(-1.5, 1.5)

    elif "Circunferencia y arco" in name or name == "Circunferencia":
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, "Circunferencia y Arco de Curva")
        t = np.linspace(0, 2 * np.pi, 200)
        ax.plot(2 * np.cos(t), 2 * np.sin(t), color=GRID, lw=1.5, linestyle="--")
        t_arc = np.linspace(0, np.pi / 2, 100)
        ax.plot(2 * np.cos(t_arc), 2 * np.sin(t_arc), color=RED, lw=3)
        ax.set_aspect("equal", "box")
        ax.set_xlim(-2.5, 2.5)
        ax.set_ylim(-2.5, 2.5)

    elif name == "Cardioide":
        ax = fig.add_subplot(111, polar=True)
        t = np.linspace(0, 2 * np.pi, 200)
        r = 2 * (1 - np.cos(t))
        ax.plot(t, r, color=INK, lw=2)
        ax.set_title("Cardioide $r = 2(1 - \\cos \\theta)$", color=RED, fontsize=16, pad=12)

    elif "Elipse canónica" in name or name == "Elipse":
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, "Elipse $\\frac{x^2}{a^2} + \\frac{y^2}{b^2} = 1$")
        t = np.linspace(0, 2 * np.pi, 200)
        ax.plot(3 * np.cos(t), 2 * np.sin(t), color=INK, lw=2)
        ax.set_aspect("equal", "box")
        ax.set_xlim(-3.5, 3.5)
        ax.set_ylim(-2.5, 2.5)

    elif "Hipérbola" in name or "Rama de hipérbola" in name:
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, "Hipérbola $\\frac{x^2}{a^2} - \\frac{y^2}{b^2} = 1$")
        y = np.linspace(-2.5, 2.5, 200)
        x = np.sqrt(1 + (y**2) / 1.5)
        ax.plot(x, y, color=INK, lw=2)
        if "Rama" not in name:
            ax.plot(-x, y, color=INK, lw=2)
        ax.plot(y, y, color=GRID, linestyle=":")
        ax.plot(y, -y, color=GRID, linestyle=":")
        ax.set_xlim(-3.5, 3.5)
        ax.set_ylim(-3, 3)

    elif "Parábola y triángulo" in name or name == "Parábola":
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, "Parábola $y = x^2$")
        x = np.linspace(-2, 2, 200)
        ax.plot(x, x**2, color=INK, lw=2)
        if "triángulo" in name:
            ax.plot([-1, 0, 1, -1], [1, 0, 1, 1], color=RED, lw=1.5, linestyle="--")
        ax.set_xlim(-2.5, 2.5)
        ax.set_ylim(-0.5, 4.5)

    elif name == "Coordenadas polares":
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, "Coordenadas Polares $(r, \\theta)$")
        ax.plot([0, 2], [0, 1.5], color=RED, lw=2)
        ax.plot(2, 1.5, "o", color=INK)
        ax.text(2.1, 1.5, "$P(r, \\theta)$", color=INK, fontsize=15)
        t = np.linspace(0, np.arctan(1.5 / 2), 50)
        ax.plot(0.8 * np.cos(t), 0.8 * np.sin(t), color=GREEN, lw=1.5)
        ax.text(0.9, 0.3, "$\\theta$", color=GREEN, fontsize=15)
        ax.set_xlim(-0.5, 3)
        ax.set_ylim(-0.5, 2.5)

    elif name in ("Curva suave", "Trayectoria con lazo", "Camino cerrado"):
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, name)
        t = np.linspace(0, 2 * np.pi, 200)
        if name == "Trayectoria con lazo":
            ax.plot(np.sin(t), np.sin(2 * t), color=INK, lw=2)
        elif name == "Camino cerrado":
            ax.plot(2 * np.cos(t) + np.cos(2 * t), 2 * np.sin(t) - np.sin(2 * t), color=INK, lw=2)
        else:
            x = np.linspace(-2, 2, 200)
            ax.plot(x, np.sin(2 * x) + 0.3 * x**2, color=INK, lw=2)
        ax.set_xlim(-3, 3)
        ax.set_ylim(-3, 3)

    elif "Curvas de nivel" in name:
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, name)
        t = np.linspace(0, 2 * np.pi, 100)
        if "Circunferencias" in name:
            for r_val in [0.8, 1.4, 2.0, 2.6]:
                ax.plot(r_val * np.cos(t), r_val * np.sin(t), color=INK, lw=1.5)
                ax.text(r_val * 0.7, r_val * 0.7, f"k={r_val:.1f}", color=RED, fontsize=12)
            ax.set_xlim(-3, 3)
            ax.set_ylim(-3, 3)
            ax.set_aspect("equal")
        else:
            y = np.linspace(-3, 3, 200)
            for c in [0.5, 1.0, 2.0]:
                x = np.sqrt(np.maximum(0, c + y**2))
                ax.plot(x, y, color=INK, lw=1.2)
                ax.plot(-x, y, color=INK, lw=1.2)
            ax.set_xlim(-3.5, 3.5)
            ax.set_ylim(-3, 3)

    elif name == "Círculos osculadores":
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, "Círculo Osculador")
        x = np.linspace(-2, 2, 200)
        ax.plot(x, 0.5 * x**2, color=INK, lw=2)
        t = np.linspace(0, 2 * np.pi, 100)
        ax.plot(np.cos(t), 1 + np.sin(t), color=RED, lw=1.5, linestyle="--")
        ax.plot(0, 0, "o", color=INK)
        ax.set_aspect("equal")
        ax.set_xlim(-2.5, 2.5)
        ax.set_ylim(-0.5, 2.5)

    elif "Definición de límite" in name or "Diagrama de composición" in name or "Intervalo y curva" in name:
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, name)
        x = np.linspace(0.5, 4.5, 100)
        ax.plot(x, np.log(x) + 1, color=INK, lw=2)
        ax.plot([2, 2], [0, np.log(2) + 1], "r--", lw=1)
        ax.plot([0, 2], [np.log(2) + 1, np.log(2) + 1], "r--", lw=1)
        ax.plot(2, np.log(2) + 1, "o", color=RED)
        ax.text(2, -0.3, "$t_0$", color=INK, ha="center", fontsize=14)
        ax.text(-0.3, np.log(2) + 1, "$L$", color=INK, va="center", fontsize=14)
        ax.set_xlim(-0.5, 5)
        ax.set_ylim(-0.5, 3)

    elif "Disco" in name or "Puntos de exclusión" in name or "Intersección de dominios" in name:
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, name)
        t = np.linspace(0, 2 * np.pi, 200)
        ls = "--" if "abierto" in name or "exclusión" in name else "-"
        ax.plot(2 * np.cos(t), 2 * np.sin(t), color=RED, lw=2, linestyle=ls)
        ax.fill(2 * np.cos(t), 2 * np.sin(t), color="#bfdbfe", alpha=0.4)
        if "exclusión" in name:
            ax.plot([0, 1], [0, 1], "x", color="black", ms=8)
        ax.set_aspect("equal")
        ax.set_xlim(-3, 3)
        ax.set_ylim(-3, 3)

    elif "Recta tangente a una curva" in name or "Variación de vectores tangentes" in name:
        ax = fig.add_subplot(111)
        engine._setup_2d(ax, name)
        x = np.linspace(-1, 3, 200)
        ax.plot(x, -0.5 * (x - 1) ** 2 + 2, color=INK, lw=2)
        ax.plot([0, 2.5], [2, 2], color=RED, lw=2, linestyle="--")
        ax.arrow(1, 2, 0.8, 0, head_width=0.1, head_length=0.15, fc=RED, ec=RED)
        ax.plot(1, 2, "o", color=INK)
        ax.set_xlim(-0.5, 3.5)
        ax.set_ylim(-0.5, 3)

    # 3D
    elif any(k in name for k in ("Triedro de Frenet", "Planos osculador", "Plano normal", "Curva espacial", "Curva paramétrica en el espacio")):
        ax = fig.add_subplot(111, projection="3d")
        t = np.linspace(0, 2 * np.pi, 200)
        ax.plot(np.cos(t), np.sin(t), 0.5 * t, color=INK, lw=2)
        t0 = np.pi / 2
        p0 = [np.cos(t0), np.sin(t0), 0.5 * t0]
        T = np.array([-np.sin(t0), np.cos(t0), 0.5])
        T = T / np.linalg.norm(T)
        N = np.array([-np.cos(t0), -np.sin(t0), 0])
        B = np.cross(T, N)
        ax.quiver(p0[0], p0[1], p0[2], T[0], T[1], T[2], color="red", length=0.8, normalize=True)
        ax.quiver(p0[0], p0[1], p0[2], N[0], N[1], N[2], color="green", length=0.8, normalize=True)
        ax.quiver(p0[0], p0[1], p0[2], B[0], B[1], B[2], color="blue", length=0.8, normalize=True)
        ax.set_title(name, color=RED, fontsize=15)
        ax.tick_params(labelsize=10)

    elif "Cilindro" in name or "Superficie cilíndrica" in name:
        ax = fig.add_subplot(111, projection="3d")
        z = np.linspace(-2, 2, 20)
        t = np.linspace(0, 2 * np.pi, 40)
        Z, T = np.meshgrid(z, t)
        if "elíptico" in name:
            X, Y = 2 * np.cos(T), 1 * np.sin(T)
        elif "parabólico" in name:
            X, Z = np.meshgrid(np.linspace(-2, 2, 30), np.linspace(-2, 2, 20))
            Y = X**2 / 2
        elif "hiperbólico" in name:
            X, Z = np.meshgrid(np.linspace(-2, 2, 30), np.linspace(-2, 2, 20))
            Y = np.sqrt(1 + X**2)
        else:
            X, Y = np.cos(T), np.sin(T)
        ax.plot_wireframe(X, Y, Z, color=INK, rstride=3, cstride=3, alpha=0.5, lw=0.8)
        ax.set_title(name, color=RED, fontsize=15)
        ax.tick_params(labelsize=10)

    elif "Cono" in name:
        ax = fig.add_subplot(111, projection="3d")
        R, T = np.meshgrid(np.linspace(0, 2, 20), np.linspace(0, 2 * np.pi, 40))
        X, Y, Z = R * np.cos(T), R * np.sin(T), R
        ax.plot_wireframe(X, Y, Z, color=INK, rstride=2, cstride=3, alpha=0.5, lw=0.8)
        ax.plot_wireframe(X, Y, -Z, color=INK, rstride=2, cstride=3, alpha=0.5, lw=0.8)
        ax.set_title("Cono Cuádrico $z^2 = x^2 + y^2$", color=RED, fontsize=15)
        ax.tick_params(labelsize=10)

    elif "Esfera" in name:
        ax = fig.add_subplot(111, projection="3d")
        u, v = np.linspace(0, 2 * np.pi, 30), np.linspace(0, np.pi, 20)
        X = np.outer(np.cos(u), np.sin(v))
        Y = np.outer(np.sin(u), np.sin(v))
        Z = np.outer(np.ones(np.size(u)), np.cos(v))
        ax.plot_wireframe(X, Y, Z, color=INK, rstride=2, cstride=2, alpha=0.5, lw=0.8)
        ax.set_title(name, color=RED, fontsize=15)
        ax.tick_params(labelsize=10)

    elif "Elipsoide" in name:
        ax = fig.add_subplot(111, projection="3d")
        u, v = np.linspace(0, 2 * np.pi, 30), np.linspace(0, np.pi, 20)
        X = 2 * np.outer(np.cos(u), np.sin(v))
        Y = 1.2 * np.outer(np.sin(u), np.sin(v))
        Z = 0.8 * np.outer(np.ones(np.size(u)), np.cos(v))
        ax.plot_wireframe(X, Y, Z, color=INK, rstride=2, cstride=2, alpha=0.5, lw=0.8)
        ax.set_title(name, color=RED, fontsize=15)
        ax.tick_params(labelsize=10)

    elif "Paraboloide" in name:
        ax = fig.add_subplot(111, projection="3d")
        X, Y = np.meshgrid(np.linspace(-2, 2, 30), np.linspace(-2, 2, 30))
        if "hiperbólico" in name:
            Z = X**2 - Y**2
            ax.set_title("Paraboloide Hiperbólico", color=RED, fontsize=15)
        else:
            Z = X**2 + Y**2
            ax.set_title("Paraboloide Elíptico $z = x^2 + y^2$", color=RED, fontsize=15)
        ax.plot_wireframe(X, Y, Z, color=INK, rstride=2, cstride=2, alpha=0.5, lw=0.8)
        ax.tick_params(labelsize=10)

    elif "Hiperboloide" in name:
        ax = fig.add_subplot(111, projection="3d")
        U, V = np.meshgrid(np.linspace(-1.5, 1.5, 20), np.linspace(0, 2 * np.pi, 30))
        if "dos hojas" in name:
            X, Y, Z = np.sinh(U) * np.cos(V), np.sinh(U) * np.sin(V), np.cosh(U)
            ax.plot_wireframe(X, Y, Z, color=INK, rstride=2, cstride=2, alpha=0.5, lw=0.8)
            ax.plot_wireframe(X, Y, -Z, color=INK, rstride=2, cstride=2, alpha=0.5, lw=0.8)
            ax.set_title("Hiperboloide de dos hojas", color=RED, fontsize=15)
        else:
            X, Y, Z = np.cosh(U) * np.cos(V), np.cosh(U) * np.sin(V), np.sinh(U)
            ax.plot_wireframe(X, Y, Z, color=INK, rstride=2, cstride=2, alpha=0.5, lw=0.8)
            ax.set_title("Hiperboloide de una hoja", color=RED, fontsize=15)
        ax.tick_params(labelsize=10)

    elif "Vectores" in name or "Superficie de dos variables" in name or "Intersección" in name:
        ax = fig.add_subplot(111, projection="3d")
        X, Y = np.meshgrid(np.linspace(-2, 2, 25), np.linspace(-2, 2, 25))
        Z = np.sin(X) * np.cos(Y)
        ax.plot_wireframe(X, Y, Z, color=INK, rstride=2, cstride=2, alpha=0.5, lw=0.8)
        ax.set_title(name, color=RED, fontsize=15)
        ax.tick_params(labelsize=10)

    else:
        fig.clf()
        if is_3d:
            ax = fig.add_subplot(111, projection="3d")
            u = np.linspace(0, 4 * np.pi, 200)
            ax.plot(np.cos(u), np.sin(u), 0.2 * u, color=RED, lw=2)
            ax.set_title(name, color=RED, fontsize=14, fontfamily=engine.font_family)
            ax.tick_params(labelsize=9)
        else:
            ax = fig.add_subplot(111)
            engine._setup_2d(ax, name)
            x = np.linspace(-3, 3, 100)
            ax.plot(x, np.sin(x), color=INK, lw=2)
