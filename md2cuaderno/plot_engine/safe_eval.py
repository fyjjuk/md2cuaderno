"""Safe AST-based mathematical expression evaluator (no eval())."""

from __future__ import annotations

import ast
import operator
from typing import Any, Dict, Optional

import numpy as np


class UnsafeExpressionError(ValueError):
    """Raised when an expression contains disallowed syntax or identifiers."""


SAFE_MATH: Dict[str, Any] = {
    "sin": np.sin,
    "cos": np.cos,
    "tan": np.tan,
    "arcsin": np.arcsin,
    "arccos": np.arccos,
    "arctan": np.arctan,
    "sinh": np.sinh,
    "cosh": np.cosh,
    "tanh": np.tanh,
    "exp": np.exp,
    "log": np.log,
    "sqrt": np.sqrt,
    "abs": np.abs,
    "pi": np.pi,
    "e": np.e,
    "a": 1.0,
    "b": 1.0,
    "c": 1.0,
    "k": 1.0,
    "R": 1.0,
}

_BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}

_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_MAX_AST_NODES = 200
_MAX_SCALAR_EXPONENT = 100.0


def _eval_node(node: ast.AST, env: Dict[str, Any]) -> Any:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body, env)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        raise UnsafeExpressionError(f"Unsupported constant: {type(node.value).__name__}")

    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        raise UnsafeExpressionError(f"Unknown identifier: {node.id}")

    if isinstance(node, ast.UnaryOp):
        op_fn = _UNARY_OPS.get(type(node.op))
        if op_fn is None:
            raise UnsafeExpressionError(f"Unsupported unary operator: {type(node.op).__name__}")
        return op_fn(_eval_node(node.operand, env))

    if isinstance(node, ast.BinOp):
        op_fn = _BINARY_OPS.get(type(node.op))
        if op_fn is None:
            raise UnsafeExpressionError(f"Unsupported binary operator: {type(node.op).__name__}")
        left = _eval_node(node.left, env)
        right = _eval_node(node.right, env)
        if isinstance(node.op, ast.Pow) and isinstance(right, (int, float)) and abs(right) > _MAX_SCALAR_EXPONENT:
            raise UnsafeExpressionError("Exponent exceeds safe limit")
        return op_fn(left, right)

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords:
            raise UnsafeExpressionError("Only direct calls to whitelisted math functions are allowed")
        fn = env.get(node.func.id)
        if not callable(fn):
            raise UnsafeExpressionError(f"Disallowed function: {node.func.id}")
        args = [_eval_node(arg, env) for arg in node.args]
        return fn(*args)

    raise UnsafeExpressionError(f"Disallowed AST node: {type(node).__name__}")


def safe_eval_math(expr: str, variables: Optional[Dict[str, Any]] = None) -> Any:
    """Safely evaluate a mathematical expression string using an AST whitelist."""
    if not isinstance(expr, str) or not expr.strip():
        raise UnsafeExpressionError("Empty expression")

    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpressionError(f"Invalid math syntax: {exc}") from exc

    node_count = sum(1 for _ in ast.walk(tree))
    if node_count > _MAX_AST_NODES:
        raise UnsafeExpressionError("Expression exceeds maximum allowed complexity")

    env = dict(SAFE_MATH)
    if variables:
        env.update(variables)
    return _eval_node(tree, env)
