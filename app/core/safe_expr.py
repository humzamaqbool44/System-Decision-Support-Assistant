"""
Deterministic AST-Whitelisted Mathematical & Boolean Expression Evaluator (SysPilot v4.0).

Eliminates raw Python `eval()` across all physics, PLM catalog, MCDA synthesis,
Monte Carlo UQ, V-Model, and SysML v2 constraint engines. Only pure arithmetic,
comparisons, boolean combinators, whitelisted math primitives, and public dot-attribute
lookups on registered scope objects are permitted.
"""
from __future__ import annotations

import ast
import math
from typing import Any, Callable, Dict

import numpy as np

_ALLOWED_CALLABLE_NAMES = frozenset({
    "sqrt", "sin", "cos", "tan", "asin", "acos", "atan",
    "exp", "ln", "log", "log10", "abs", "min", "max",
    "minimum", "maximum", "round",
})

_DEFAULT_FUNCS: Dict[str, Callable[..., Any]] = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "exp": math.exp,
    "ln": math.log,
    "log": math.log,
    "log10": math.log10,
    "abs": abs,
    "min": min,
    "max": max,
    "round": round,
}


def _apply_cmp(op: ast.cmpop, left: Any, right: Any) -> Any:
    if isinstance(op, ast.LtE):
        return left <= right
    if isinstance(op, ast.GtE):
        return left >= right
    if isinstance(op, ast.Lt):
        return left < right
    if isinstance(op, ast.Gt):
        return left > right
    if isinstance(op, ast.Eq):
        return left == right
    if isinstance(op, ast.NotEq):
        return left != right
    raise ValueError(f"Disallowed comparison operator: {type(op).__name__}")


def _combine_bool(is_and: bool, values: list[Any]) -> Any:
    acc = values[0]
    for nxt in values[1:]:
        if isinstance(acc, np.ndarray) or isinstance(nxt, np.ndarray):
            acc = np.logical_and(acc, nxt) if is_and else np.logical_or(acc, nxt)
        else:
            acc = (bool(acc) and bool(nxt)) if is_and else (bool(acc) or bool(nxt))
    return acc


class _SafeMathEvaluator(ast.NodeVisitor):
    def __init__(self, scope: Dict[str, Any]):
        self._scope = scope

    def visit_Expression(self, node: ast.Expression) -> Any:
        return self.visit(node.body)

    def visit_Constant(self, node: ast.Constant) -> Any:
        if isinstance(node.value, (int, float, bool, str)):
            return node.value
        raise ValueError(f"Unsupported literal type: {type(node.value).__name__}")

    def visit_Name(self, node: ast.Name) -> Any:
        ident = node.id
        if ident.startswith("_"):
            raise ValueError(f"Private/dunder identifier '{ident}' is forbidden.")
        if ident in ("True", "False"):
            return ident == "True"
        if ident in self._scope:
            return self._scope[ident]
        if ident in _DEFAULT_FUNCS:
            return _DEFAULT_FUNCS[ident]
        raise NameError(f"Unknown symbol '{ident}' in expression.")

    def visit_Attribute(self, node: ast.Attribute) -> Any:
        if node.attr.startswith("_"):
            raise ValueError(f"Access to private/dunder attribute '{node.attr}' is forbidden.")
        base_obj = self.visit(node.value)
        if isinstance(base_obj, dict):
            if node.attr in base_obj:
                return base_obj[node.attr]
            raise AttributeError(f"Key '{node.attr}' not found in {list(base_obj.keys())}")
        return getattr(base_obj, node.attr)

    def visit_UnaryOp(self, node: ast.UnaryOp) -> Any:
        operand = self.visit(node.operand)
        if isinstance(node.op, ast.UAdd):
            return +operand
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.Not):
            if isinstance(operand, np.ndarray):
                return np.logical_not(operand)
            return not bool(operand)
        raise ValueError(f"Disallowed unary operator: {type(node.op).__name__}")

    def visit_BinOp(self, node: ast.BinOp) -> Any:
        left = self.visit(node.left)
        right = self.visit(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
        if isinstance(node.op, ast.FloorDiv):
            return left // right
        if isinstance(node.op, ast.Mod):
            return left % right
        if isinstance(node.op, ast.Pow):
            return left ** right
        raise ValueError(f"Disallowed binary operator: {type(node.op).__name__}")

    def visit_Compare(self, node: ast.Compare) -> Any:
        left = self.visit(node.left)
        results = []
        for op, comparator in zip(node.ops, node.comparators):
            right = self.visit(comparator)
            results.append(_apply_cmp(op, left, right))
            left = right
        return _combine_bool(True, results) if len(results) > 1 else results[0]

    def visit_BoolOp(self, node: ast.BoolOp) -> Any:
        vals = [self.visit(v) for v in node.values]
        if isinstance(node.op, ast.And):
            return _combine_bool(True, vals)
        if isinstance(node.op, ast.Or):
            return _combine_bool(False, vals)
        raise ValueError(f"Disallowed boolean operator: {type(node.op).__name__}")

    def visit_Call(self, node: ast.Call) -> Any:
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only direct whitelisted mathematical function calls are allowed.")
        fn_name = node.func.id
        if fn_name not in _ALLOWED_CALLABLE_NAMES:
            raise ValueError(f"Function '{fn_name}' is not in the mathematical whitelist.")
        fn = self._scope.get(fn_name) or _DEFAULT_FUNCS.get(fn_name)
        if not callable(fn):
            raise ValueError(f"Whitelisted function '{fn_name}' is not available in current scope.")
        if node.keywords:
            raise ValueError("Keyword arguments are not permitted in mathematical expressions.")
        args = [self.visit(a) for a in node.args]
        return fn(*args)

    def generic_visit(self, node: ast.AST) -> Any:
        raise ValueError(f"Disallowed AST construct '{type(node).__name__}' in deterministic expression.")


def safe_eval_expr(expr: str, scope: Dict[str, Any]) -> Any:
    """Safely parses and evaluates a mathematical/logical expression using an AST whitelist."""
    cleaned = expr.strip()
    tree = ast.parse(cleaned, mode="eval")
    return _SafeMathEvaluator(scope).visit(tree)
