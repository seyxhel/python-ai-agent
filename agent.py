"""A beginner-friendly OpenRouter agent with a simple tool-calling loop."""

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dotenv import load_dotenv

from tools import AVAILABLE_TOOLS, TOOL_DEFINITIONS


# ---------------------------------------------------------------------------
# Quick-testing option: paste a key here if you do not want to use a .env file.
# The .env value takes precedence; do not commit a real API key to source control.
OPENROUTER_API_KEY = "PASTE_YOUR_OPENROUTER_API_KEY_HERE"

# Change this to another OpenRouter model ID that supports tool calling.
# This free, tool-capable model is pinned instead of routing to a different
# model on different turns.
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_TOOL_ROUNDS = 5

SYSTEM_PROMPT = """You are a helpful beginner-friendly AI agent.
Answer clearly and concisely. Use the available tools when they are useful:
- current_time for the current time in a timezone
- calculate for arithmetic
- analyze_text for text statistics
The conversation messages included after this system message are your memory for
this chat. Review earlier turns for names, preferences, facts, and decisions the
user shared, and use them when answering follow-up questions. Do not say you
cannot remember something if it appears in the supplied conversation. If a
detail does not appear there, say it has not been shared in this chat.
If the user assigns you a name, use the latest name they assigned when asked
what your name is.
Do not claim to have used a tool unless a tool result is present in the conversation.
The tool results are observations; use them to produce the final answer.
Never reveal private chain-of-thought. A brief explanation of what you did is fine."""

_PLACEHOLDER_KEY = "PASTE_YOUR_OPENROUTER_API_KEY_HERE"


def _get_api_key() -> str | None:
    """Load .env values, then fall back to the clearly marked code placeholder."""
    load_dotenv()
    environment_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if environment_key and environment_key != _PLACEHOLDER_KEY:
        return environment_key
    if OPENROUTER_API_KEY.strip() != _PLACEHOLDER_KEY:
        return OPENROUTER_API_KEY.strip()
    return None


def _request_model(messages: list[dict[str, Any]], api_key: str) -> dict[str, Any]:
    """Send one OpenAI-compatible chat-completions request to OpenRouter."""
    body = {
        "model": OPENROUTER_MODEL,
        "messages": messages,
        "tools": TOOL_DEFINITIONS,
        "tool_choice": "auto",
        "temperature": 0.2,
    }
    request = Request(
        OPENROUTER_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:7860",
            "X-Title": "Local Beginner AI Agent",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=90) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        if error.code == 429:
            raise RuntimeError(
                "OpenRouter is rate-limiting requests for this model. Please wait "
                "for your limit to reset, or choose another available model in "
                "`agent.py`."
            ) from error
        if error.code in (401, 403):
            raise RuntimeError(
                "OpenRouter rejected the API key or it does not have access to "
                "this model. Check `OPENROUTER_API_KEY` and your model access."
            ) from error
        if error.code == 402:
            raise RuntimeError(
                "OpenRouter reports that this request requires available credits. "
                "Check your OpenRouter account balance or choose a free model."
            ) from error
        raise RuntimeError(
            f"OpenRouter request failed with HTTP {error.code}. Check your API "
            "key, selected model, and OpenRouter service status."
        ) from error
    except URLError as error:
        raise RuntimeError(
            f"Could not connect to OpenRouter: {error.reason}. "
            "Check your internet connection and try again."
        ) from error
    except TimeoutError as error:
        raise RuntimeError("The OpenRouter request timed out. Please try again.") from error
    except json.JSONDecodeError as error:
        raise RuntimeError("OpenRouter returned a response that was not valid JSON.") from error


def _run_tool(name: str, raw_arguments: str) -> str:
    """Parse tool arguments and call only a tool in the local allowlist."""
    tool = AVAILABLE_TOOLS.get(name)
    if tool is None:
        return f"Tool error: '{name}' is not an available tool."

    try:
        arguments = json.loads(raw_arguments or "{}")
    except json.JSONDecodeError:
        return "Tool error: the model supplied invalid JSON arguments."
    if not isinstance(arguments, dict):
        return "Tool error: tool arguments must be a JSON object."

    try:
        result = tool(**arguments)
    except TypeError as error:
        # TypeError here typically means the model omitted or misnamed an argument.
        return f"Tool error: invalid arguments for {name}: {error}"
    except (ValueError, ArithmeticError) as error:
        return f"Tool error: {error}"
    return str(result)


def run_agent(user_message: str, history: list[Any] | None = None) -> str:
    """Run Think → Act → Observe → Final Answer for one chat turn.

    The model decides whether to call tools. We show a concise trace of actual
    tool calls and results, but do not expose or request the model's private
    chain-of-thought.
    """
    api_key = _get_api_key()
    if not api_key:
        return (
            "⚠️ OpenRouter API key not found. Copy `.env.example` to `.env` and "
            "replace the value of `OPENROUTER_API_KEY`, or paste your key into "
            "the marked placeholder in `agent.py`."
        )
    if not user_message.strip():
        return "Please enter a message so the agent knows what to help with."

    # Forward the full active chat so earlier user facts remain available.
    prior_messages: list[dict[str, str]] = []
    for item in history or []:
        if isinstance(item, dict):
            role = item.get("role")
            content = item.get("content")
            if role in ("user", "assistant") and isinstance(content, str) and content:
                prior_messages.append({"role": role, "content": content})
        elif isinstance(item, (tuple, list)) and len(item) == 2:
            # Gradio 5's default chat history uses [user, assistant] pairs.
            user_text, assistant_text = item
            if isinstance(user_text, str) and user_text:
                prior_messages.append({"role": "user", "content": user_text})
            if isinstance(assistant_text, str) and assistant_text:
                prior_messages.append({"role": "assistant", "content": assistant_text})

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *prior_messages,
        {"role": "user", "content": user_message},
    ]
    trace = ["**Think** — Let me consider your request."]
    tools_used = False

    for round_number in range(MAX_TOOL_ROUNDS + 1):
        response = _request_model(messages, api_key)
        choices = response.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("OpenRouter did not return a chat completion.")

        assistant_message = choices[0].get("message", {})
        if not isinstance(assistant_message, dict):
            raise RuntimeError("OpenRouter returned an invalid assistant message.")
        messages.append(assistant_message)

        tool_calls = assistant_message.get("tool_calls") or []
        if not tool_calls:
            answer = assistant_message.get("content")
            if not isinstance(answer, str) or not answer.strip():
                raise RuntimeError(
                    "The model returned neither a text answer nor a tool call. "
                    "Try a different tool-capable model in agent.py."
                )
            if not tools_used:
                trace.append("**Act** — No tool was needed.")
            trace.append(f"**Final Answer** — {answer.strip()}")
            return "\n\n".join(trace)

        if round_number == MAX_TOOL_ROUNDS:
            raise RuntimeError(
                f"The agent reached its limit of {MAX_TOOL_ROUNDS} tool rounds "
                "without a final answer. Try a simpler request or a different model."
            )

        tools_used = True
        for tool_call in tool_calls:
            function = tool_call.get("function", {})
            name = function.get("name", "")
            arguments = function.get("arguments", "{}")
            if not isinstance(name, str) or not isinstance(arguments, str):
                result = "Tool error: the model returned an invalid tool call."
                name = str(name)
            else:
                result = _run_tool(name, arguments)

            trace.append(f"**Act** — Calling `{name}` with `{arguments}`.")
            trace.append(f"**Observe** — {result}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.get("id", ""),
                    "content": result,
                }
            )

    raise RuntimeError("The agent could not complete the request.")
