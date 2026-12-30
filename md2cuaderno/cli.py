"""Command-line interface for md2cuaderno."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from typing import Optional, Sequence

from .pipeline import audit_markdown, compile_markdown


def _configure_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="==> %(message)s")


def _run_compile(args: argparse.Namespace) -> int:
    if not os.path.exists(args.input_md):
        print(f"Error: No se encontró el archivo de entrada '{args.input_md}'", file=sys.stderr)
        return 1

    with open(args.input_md, "r", encoding="utf-8") as f:
        md_text = f.read()

    res = compile_markdown(
        markdown_text=md_text,
        output_pdf=args.output,
        profile_path=args.profile,
        glossary_path=args.glossary,
        plot_engine_name=args.plot_engine,
        preview=args.preview,
        noise_intensity=args.noise_intensity,
        use_cache=not args.no_cache,
        apply_hardware_calibration=args.hw_calibrate,
    )
    print(
        f"==> Proceso completado en {res.elapsed_ms}ms: {res.output_pdf} "
        f"({res.page_count} páginas, {len(res.overflow_report)} alertas de desborde)"
    )
    return 0


def _run_audit(args: argparse.Namespace) -> int:
    if not os.path.exists(args.input_md):
        print(f"Error: No se encontró el archivo de entrada '{args.input_md}'", file=sys.stderr)
        return 1

    with open(args.input_md, "r", encoding="utf-8") as f:
        md_text = f.read()

    result = audit_markdown(
        markdown_text=md_text,
        profile_path=args.profile,
        glossary_path=args.glossary,
        plot_engine_name=args.plot_engine,
    )
    issues = result.get("issues", [])
    print(f"=== AUDITORÍA HTML: {result.get('totalPages', 0)} páginas | {len(issues)} problemas detectados ===")
    by_type: dict = {}
    for iss in issues:
        by_type.setdefault(iss["type"], []).append(iss)
    for issue_type, items in sorted(by_type.items()):
        print(f"\n[{issue_type}] ({len(items)} casos):")
        for it in items[:25]:
            print(f"  - Pág {it['page']}: {it['detail']}")

    if args.report_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.report_json)), exist_ok=True)
        with open(args.report_json, "w", encoding="utf-8") as fp:
            json.dump(result, fp, indent=2, ensure_ascii=False)
        print(f"\nReporte guardado en {args.report_json}")

    critical = {i["type"] for i in issues} & {"KATEX_ERROR", "BROKEN_IMAGE", "PAGE_OVERFLOW", "UNPARSED_PLOT"}
    return 2 if critical else 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv_list = list(sys.argv[1:] if argv is None else argv)

    # Subcommand routing: "audit" or "studio"; default to compile for backwards compatibility
    if argv_list and argv_list[0] == "audit":
        parser = argparse.ArgumentParser(prog="md2cuaderno audit", description="Audita el HTML renderizado sin generar PDF.")
        parser.add_argument("input_md", help="Archivo Markdown a auditar")
        parser.add_argument("--profile", default="resources/profiles/justus_2caras.json")
        parser.add_argument("--glossary", default="resources/profiles/glossary.json")
        parser.add_argument("--plot-engine", choices=["notebook", "xkcd", "clean"], default="notebook")
        parser.add_argument("--report-json", default="", help="Ruta opcional para guardar reporte JSON")
        parser.add_argument("-v", "--verbose", action="store_true")
        args = parser.parse_args(argv_list[1:])
        _configure_logging(args.verbose)
        return _run_audit(args)

    if argv_list and argv_list[0] == "studio":
        from .studio.server import main as studio_main
        return studio_main(argv_list[1:])

    if argv_list and argv_list[0] == "calibrate-sheet":
        from .calibration import generate_universal_calibration_pdf

        parser = argparse.ArgumentParser(
            prog="md2cuaderno calibrate-sheet",
            description="Genera el PDF Universal de Ajuste (100x100 mm) para calibrar tu cuaderno e impresora.",
        )
        parser.add_argument("--faces", type=int, default=2, help="Número de caras/páginas (1, 2, 4, ...)")
        parser.add_argument("-o", "--output", default="ajuste_universal.pdf", help="Ruta del PDF de salida")
        args = parser.parse_args(argv_list[1:])
        generate_universal_calibration_pdf(num_faces=args.faces, output_path=args.output)
        print(f"==> PDF Universal de Ajuste ({args.faces} caras) generado en: {args.output}")
        return 0

    parser = argparse.ArgumentParser(
        prog="md2cuaderno",
        description="md2cuaderno: Convierte archivos Markdown en PDFs manuscritos calibrados para cuaderno físico.",
    )
    parser.add_argument("input_md", help="Ruta al archivo Markdown de entrada (.md)")
    parser.add_argument("-o", "--output", default="Cuaderno - Impresion.pdf", help="Ruta del PDF generado")
    parser.add_argument("--plot-engine", choices=["notebook", "xkcd", "clean"], default="notebook")
    parser.add_argument("--glossary", default="resources/profiles/glossary.json")
    parser.add_argument("--preview", action="store_true", help="Superpone el escaneo del cuaderno al fondo")
    parser.add_argument("--profile", default="resources/profiles/justus_2caras.json")
    parser.add_argument("--noise-intensity", choices=["off", "low", "medium", "high"], default=None, metavar="NIVEL")
    parser.add_argument("--no-cache", action="store_true", help="Regenera todos los gráficos ignorando la caché")
    parser.add_argument("--hw-calibrate", action="store_true", help="Aplica scale_x/scale_y y print_offset_mm del perfil en modo impresión")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv_list)
    _configure_logging(args.verbose)
    return _run_compile(args)


if __name__ == "__main__":
    raise SystemExit(main())
