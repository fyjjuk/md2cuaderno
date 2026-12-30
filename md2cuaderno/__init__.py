"""md2cuaderno: Compila Markdown matemático en PDFs manuscritos calibrados."""

from .compiler import CompileStats, NotebookCompiler
from .config import MoldConfig, NoiseConfig, NotebookProfile
from .glossary import Glossary, PrefixRule
from .parser import MarkdownParser
from .pipeline import CompileResult, audit_markdown, compile_markdown
from .plot_engine import ENGINES, create_plot_engine

__all__ = [
    "NotebookProfile",
    "NoiseConfig",
    "MoldConfig",
    "Glossary",
    "PrefixRule",
    "MarkdownParser",
    "NotebookCompiler",
    "CompileStats",
    "CompileResult",
    "compile_markdown",
    "audit_markdown",
    "create_plot_engine",
    "ENGINES",
]
