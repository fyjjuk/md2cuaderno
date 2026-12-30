from abc import ABC, abstractmethod
import os
import numpy as np

class BasePlotEngine(ABC):
    def __init__(self, font_path: str = "fonts/ReenieBeanie-Regular.ttf", ink_color: str = "#1e3a8a", red_color: str = "#dc2626"):
        self.font_path = font_path
        self.ink_color = ink_color
        self.red_color = red_color
        self.green_color = "#15803d"
        self.grid_color = "#cbd5e1"
        self.font_family = "Reenie Beanie"
        
    @abstractmethod
    def render(self, plot_title: str, plot_spec: dict, output_path: str) -> bool:
        """
        Renders a plot into output_path (PNG file).
        """
        pass

    def _render_dynamic(self, fig, dyn: dict, title: str) -> bool:
        try:
            fig.clf() # Ensure a totally clean figure
            dtype = dyn.get("type")
            INK = self.ink_color
            RED = self.red_color
            GREEN = self.green_color
            font_family = self.font_family
            
            # =========================================================
            # 1. 3D Objects
            # =========================================================
            if dtype == "multi_parametric_3d":
                ax = fig.add_subplot(111, projection='3d')
                curves = dyn.get('curves', [])
                colors = [RED, INK, GREEN]
                styles = ['-', '--', ':']
                for idx, c in enumerate(curves):
                    col = colors[idx % len(colors)]
                    st = styles[idx % len(styles)]
                    t_vals = np.linspace(c.get('t_min', -2.0), c.get('t_max', 2.0), 200)
                    xs = c['fn_x'](t_vals)
                    ys = c['fn_y'](t_vals)
                    zs = c['fn_z'](t_vals)
                    valid = np.isfinite(xs) & np.isfinite(ys) & np.isfinite(zs)
                    if np.any(valid):
                        ax.plot(xs[valid], ys[valid], zs[valid], color=col, linestyle=st, lw=2, label=c.get('label', f"Curva {idx+1}"))
                ax.legend(prop={'family': font_family, 'size': 11}, loc='upper left')
                ax.set_title(title, color=RED, fontsize=14, fontfamily=font_family)
                ax.tick_params(labelsize=9)
                return True

            elif dtype == "parametric_3d":
                ax = fig.add_subplot(111, projection='3d')
                t_min = dyn.get("t_min", 0.0)
                t_max = dyn.get("t_max", 2*np.pi)
                t = np.linspace(t_min, t_max, 250)
                x = dyn["fn_x"](t)
                y = dyn["fn_y"](t)
                z = dyn["fn_z"](t)
                valid = np.isfinite(x) & np.isfinite(y) & np.isfinite(z)
                if np.any(valid):
                    ax.plot(x[valid], y[valid], z[valid], color=RED, lw=2.2)
                # Plot reference point / center of curvature if given
                pt = dyn.get("point")
                if pt is not None:
                    ax.plot([pt[0]], [pt[1]], [pt[2]], 'o', color=INK, ms=6)
                    ax.text(pt[0], pt[1], pt[2], " C", color=INK, fontsize=12, fontfamily=font_family)
                ax.set_title(title, color=RED, fontsize=14, fontfamily=font_family)
                ax.tick_params(labelsize=9)
                return True

            elif dtype == "circle_3d":
                ax = fig.add_subplot(111, projection='3d')
                c = dyn.get("center", (0.0, 0.0, 0.0))
                R = dyn.get("radius", 2.0)
                normal = np.array(dyn.get("normal", (0.0, 0.0, 1.0)), dtype=float)
                n_norm = np.linalg.norm(normal)
                if n_norm > 1e-6:
                    normal = normal / n_norm
                else:
                    normal = np.array([0.0, 0.0, 1.0])

                # Construct orthonormal basis in the plane of the circle
                a = np.array([1.0, 0.0, 0.0]) if abs(normal[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
                u = np.cross(normal, a)
                u = u / np.linalg.norm(u)
                v = np.cross(normal, u)

                th = np.linspace(0, 2*np.pi, 200)
                circle_pts = np.array([c[0] + R*np.cos(t)*u[0] + R*np.sin(t)*v[0] for t in th])
                circle_x = circle_pts
                circle_y = np.array([c[1] + R*np.cos(t)*u[1] + R*np.sin(t)*v[1] for t in th])
                circle_z = np.array([c[2] + R*np.cos(t)*u[2] + R*np.sin(t)*v[2] for t in th])
                
                ax.plot(circle_x, circle_y, circle_z, color=RED, lw=2.5)
                ax.plot([c[0]], [c[1]], [c[2]], 'o', color=INK, ms=6)
                ax.text(c[0], c[1], c[2], " C", color=INK, fontsize=12, fontfamily=font_family)
                ax.set_title(title, color=RED, fontsize=14, fontfamily=font_family)
                ax.tick_params(labelsize=9)
                return True

            elif dtype == "cylinder_3d":
                ax = fig.add_subplot(111, projection='3d')
                subtype = dyn.get("subtype", "circular")
                axis = dyn.get("axis", "z")
                
                if subtype == "circular":
                    R = dyn.get("radius", 2.0)
                    th = np.linspace(0, 2*np.pi, 30)
                    h = np.linspace(-3, 3, 12)
                    TH, H = np.meshgrid(th, h)
                    if axis == 'z':
                        X, Y, Z = R*np.cos(TH), R*np.sin(TH), H
                    elif axis == 'x':
                        X, Y, Z = H, R*np.cos(TH), R*np.sin(TH)
                    else: # y
                        X, Y, Z = R*np.cos(TH), H, R*np.sin(TH)
                    ax.plot_wireframe(X, Y, Z, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)

                elif subtype == "parabolic":
                    u = np.linspace(-2.5, 2.5, 25)
                    v = np.linspace(-3, 3, 12)
                    U, V = np.meshgrid(u, v)
                    # x^2 = 4z -> z = x^2/4, axis y
                    X, Y, Z = U, V, 0.25 * U**2
                    ax.plot_wireframe(X, Y, Z, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)

                elif subtype == "hyperbolic":
                    u = np.linspace(-2.5, 2.5, 25)
                    v = np.linspace(-3, 3, 12)
                    U, V = np.meshgrid(u, v)
                    # y^2 - x^2 = 16 -> y = sqrt(16 + x^2), axis z
                    Y1 = np.sqrt(16.0 + U**2)
                    Y2 = -Y1
                    ax.plot_wireframe(U, Y1, V, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)
                    ax.plot_wireframe(U, Y2, V, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)

                elif subtype == "elliptic":
                    th = np.linspace(0, 2*np.pi, 30)
                    h = np.linspace(-3, 3, 12)
                    TH, H = np.meshgrid(th, h)
                    if axis == 'x':
                        # y^2/25 + (z+2)^2/4 = 1
                        X = H
                        Y = 5.0 * np.cos(TH)
                        Z = -2.0 + 2.0 * np.sin(TH)
                    else:
                        X = 3.0 * np.cos(TH)
                        Y = 2.0 * np.sin(TH)
                        Z = H
                    ax.plot_wireframe(X, Y, Z, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)

                ax.set_title(title, color=RED, fontsize=14, fontfamily=font_family)
                ax.tick_params(labelsize=9)
                return True

            elif dtype == "plane_3d":
                ax = fig.add_subplot(111, projection='3d')
                # 3x - 4y = 12 -> y = (3x - 12)/4
                x_vals = np.linspace(-2, 6, 15)
                z_vals = np.linspace(-3, 3, 10)
                X, Z = np.meshgrid(x_vals, z_vals)
                Y = (3.0 * X - 12.0) / 4.0
                ax.plot_wireframe(X, Y, Z, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)
                ax.set_title(title, color=RED, fontsize=14, fontfamily=font_family)
                ax.tick_params(labelsize=9)
                return True

            elif dtype == "quadric_3d":
                ax = fig.add_subplot(111, projection='3d')
                subtype = dyn.get("subtype", "ellipsoid")
                
                if subtype == "ellipsoid":
                    u = np.linspace(0, 2*np.pi, 30)
                    v = np.linspace(0, np.pi, 20)
                    U, V = np.meshgrid(u, v)
                    # x^2/9 + y^2/4 + z^2/36 = 1 -> a=3, b=2, c=6
                    X = 3.0 * np.outer(np.cos(u), np.sin(v)).T
                    Y = 2.0 * np.outer(np.sin(u), np.sin(v)).T
                    Z = 6.0 * np.outer(np.ones(np.size(u)), np.cos(v)).T
                    ax.plot_wireframe(X, Y, Z, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)

                elif subtype == "hyperboloid_1":
                    # 4y^2 + z^2 - 16x^2 = 1 (axis x)
                    u = np.linspace(-0.6, 0.6, 15)
                    th = np.linspace(0, 2*np.pi, 30)
                    U, TH = np.meshgrid(u, th)
                    r = np.sqrt(1.0 + 16.0 * U**2)
                    X = U
                    Y = 0.5 * r * np.cos(TH)
                    Z = r * np.sin(TH)
                    ax.plot_wireframe(X, Y, Z, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)

                elif subtype == "hyperboloid_2":
                    # y^2/9 - x^2/9 - 4z^2/9 = 1 (axis y)
                    u = np.linspace(0, 0.9, 12)
                    th = np.linspace(0, 2*np.pi, 30)
                    U, TH = np.meshgrid(u, th)
                    # Sheet 1: y >= 3
                    Y1 = 3.0 * np.cosh(U)
                    X1 = 3.0 * np.sinh(U) * np.cos(TH)
                    Z1 = 1.5 * np.sinh(U) * np.sin(TH)
                    # Sheet 2: y <= -3
                    Y2 = -Y1
                    X2 = X1
                    Z2 = Z1
                    ax.plot_wireframe(X1, Y1, Z1, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)
                    ax.plot_wireframe(X2, Y2, Z2, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)

                ax.set_title(title, color=RED, fontsize=14, fontfamily=font_family)
                ax.tick_params(labelsize=9)
                return True

            elif dtype == "cone_3d":
                ax = fig.add_subplot(111, projection='3d')
                # 16x^2 - 36y^2 + 9z^2 = 0 -> axis y
                y_vals = np.linspace(-2.5, 2.5, 20)
                th = np.linspace(0, 2*np.pi, 30)
                Y, TH = np.meshgrid(y_vals, th)
                X = 1.5 * np.abs(Y) * np.cos(TH)
                Z = 2.0 * np.abs(Y) * np.sin(TH)
                ax.plot_wireframe(X, Y, Z, color=INK, rstride=1, cstride=2, alpha=0.5, lw=0.8)
                ax.set_title(title, color=RED, fontsize=14, fontfamily=font_family)
                ax.tick_params(labelsize=9)
                return True

            elif dtype == "surface_3d":
                ax = fig.add_subplot(111, projection='3d')
                x = np.linspace(-3, 3, 25)
                y = np.linspace(-3, 3, 25)
                X, Y = np.meshgrid(x, y)
                Z = dyn["fn_z"](X, Y)
                if isinstance(Z, (int, float)):
                    Z = np.full_like(X, float(Z))
                ax.plot_wireframe(X, Y, Z, color=INK, rstride=2, cstride=2, alpha=0.5, lw=0.8)
                ax.set_title(title, color=RED, fontsize=14, fontfamily=font_family)
                ax.tick_params(labelsize=9)
                return True

            # =========================================================
            # 2. 2D Objects
            # =========================================================
            elif dtype == "circle_2d":
                ax = fig.add_subplot(111)
                self._setup_2d(ax, title)
                t = np.linspace(0, 2*np.pi, 200)
                ax.plot(np.cos(t), np.sin(t), color=INK, lw=2)
                ax.set_aspect('equal', adjustable='datalim')
                return True

            elif dtype == "explicit_2d":
                ax = fig.add_subplot(111)
                self._setup_2d(ax, title)
                x_min = dyn.get("x_min", -3.0)
                x_max = dyn.get("x_max", 3.0)
                x = np.linspace(x_min, x_max, 250)
                y = dyn["fn_y"](x)
                if isinstance(y, (int, float)):
                    y = np.full_like(x, float(y))
                valid = np.isfinite(y)
                if np.any(valid):
                    ax.plot(x[valid], y[valid], color=INK, lw=2)
                    return True

            elif dtype == "parametric_2d":
                ax = fig.add_subplot(111)
                self._setup_2d(ax, title)
                t = np.linspace(dyn.get("t_min", 0.0), dyn.get("t_max", 2*np.pi), 300)
                x = dyn["fn_x"](t)
                y = dyn["fn_y"](t)
                ax.plot(x, y, color=INK, lw=2)
                return True

            elif dtype == "polar":
                ax = fig.add_subplot(111)
                self._setup_2d(ax, title)
                th = np.linspace(dyn.get("th_min", 0.0), dyn.get("th_max", 2*np.pi), 300)
                r = dyn["fn_r"](th)
                x = r * np.cos(th)
                y = r * np.sin(th)
                ax.plot(x, y, color=INK, lw=2)
                ax.set_aspect('equal', adjustable='datalim')
                return True

        except Exception:
            fig.clf()
            return False

        return False
