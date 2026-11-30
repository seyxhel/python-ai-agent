"""Small, local tools that the agent can choose to call."""

import ast
import math
import operator
import re
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def current_time(timezone: str = "UTC") -> str:
    """Return the current local time in an IANA timezone, such as Asia/Tokyo."""
    try:
        local_now = datetime.now(ZoneInfo(timezone))
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise ValueError(
            f"Unknown timezone '{timezone}'. Use an IANA timezone such as "
            "'UTC', 'America/New_York', or 'Asia/Tokyo'."
        ) from error

    return local_now.strftime("%A, %Y-%m-%d %H:%M:%S %Z (UTC%z)")


# Only these arithmetic operations are accepted by the calculator.
_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_MAX_EXPRESSION_LENGTH = 256
_MAX_ABSOLUTE_RESULT = 1e100


def _check_numeric_result(value: int | float) -> int | float:
    """Reject non-finite or excessively large values before they can grow."""
    if type(value) not in (int, float):
        raise ValueError("Only real-number results are supported.")
    if isinstance(value, int):
        if abs(value) > _MAX_ABSOLUTE_RESULT:
            raise ValueError("The result is too large to safely display.")
    elif not math.isfinite(value) or abs(value) > _MAX_ABSOLUTE_RESULT:
        raise ValueError("The result is too large to safely display.")
    return value


def _evaluate_math_node(node: ast.AST) -> int | float:
    """Evaluate one already-parsed expression node without running Python code."""
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return _check_numeric_result(node.value)

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate_math_node(node.left)
        right = _evaluate_math_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("The exponent must be between -100 and 100.")
        return _check_numeric_result(_BINARY_OPERATORS[type(node.op)](left, right))

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _check_numeric_result(
            _UNARY_OPERATORS[type(node.op)](_evaluate_math_node(node.operand))
        )

    raise ValueError(
        "Only numbers, parentheses, +, -, *, /, //, %, and ** are allowed."
    )


def calculate(expression: str) -> str:
    """Safely calculate a basic arithmetic expression."""
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("Please provide a math expression, for example: (12 + 8) / 4.")
    if len(expression) > _MAX_EXPRESSION_LENGTH:
        raise ValueError("The expression is too long (maximum 256 characters).")

    try:
        syntax_tree = ast.parse(expression, mode="eval")
        result = _evaluate_math_node(syntax_tree.body)
    except (SyntaxError, TypeError, OverflowError, RecursionError) as error:
        raise ValueError(
            "I could not calculate that. Use a basic expression such as (12 + 8) / 4."
        ) from error
    except ZeroDivisionError as error:
        raise ValueError("Division by zero is not allowed.") from error

    return f"{expression.strip()} = {result}"


def analyze_text(text: str) -> str:
    """Return simple counts for the supplied text."""
    if not isinstance(text, str):
        raise ValueError("Please provide text to analyze.")

    # Treat a word as a run of letters or digits, optionally joined by
    # apostrophes or hyphens (for example, "don't" and "beginner-friendly").
    words = re.findall(r"[^\W_]+(?:['’-][^\W_]+)*", text, flags=re.UNICODE)
    sentences = re.findall(r"[.!?]+(?=\s|$)", text)
    return (
        f"Word count: {len(words)}\n"
        f"Character count (including spaces): {len(text)}\n"
        f"Sentence count: {len(sentences)}"
    )


# JSON schemas use the OpenAI-compatible tools format supported by OpenRouter.
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "current_time",
            "description": (
                "Get the current date and time in a named IANA timezone. "
                "Use UTC if the user does not specify a timezone."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": (
                            "IANA timezone, such as UTC, Europe/London, "
                            "or America/Los_Angeles."
                        ),
                    }
                },
                "required": ["timezone"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": (
                "Safely calculate a basic arithmetic expression. "
                "Supports numbers, parentheses, +, -, *, /, //, %, and **."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Arithmetic expression, for example (12 + 8) / 4.",
                    }
                },
                "required": ["expression"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_text",
            "description": (
                "Count words, all characters including spaces, and sentences "
                "in text provided by the user."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The text whose basic statistics are needed.",
                    }
                },
                "required": ["text"],
                "additionalProperties": False,
            },
        },
    },
]

# The agent only dispatches to this explicit allowlist, never arbitrary Python.
AVAILABLE_TOOLS = {
    "current_time": current_time,
    "calculate": calculate,
    "analyze_text": analyze_text,
}
