"""Gradio chat interface for the local OpenRouter agent."""

import os
from typing import Any

import gradio as gr

from agent import run_agent


def chat(message: str, history: list[Any]) -> str:
    """Send the latest user message and prior chat turns to the agent."""
    try:
        return run_agent(message, history)
    except RuntimeError as error:
        # Show actionable API/model errors in the chat instead of a traceback.
        return f"⚠️ {error}"


demo = gr.ChatInterface(
    fn=chat,
    title="OpenRouter First Agent",
    description=(
        "A small local agent that can decide to use a time, calculator, or text "
        "analysis tool. It displays the Think → Act → Observe → Final Answer "
        "workflow for each response."
    ),
    examples=[
        "What time is it in Asia/Tokyo?",
        "Calculate (128 * 7) / 4.",
        "Analyze this text: Agents can use tools. Tools provide observations!",
        "What is 15% of 240?",
    ],
)


if __name__ == "__main__":
    # Render supplies PORT and requires the web server to bind to 0.0.0.0.
    # The fallback keeps the same local development URL and port.
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", "7860")),
    )
