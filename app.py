"""Gradio chat interface for the local OpenRouter agent."""

import os
from typing import Any

import gradio as gr

from agent import run_agent


def chat(
    message: str,
    history: list[Any],
    active_conversation: list[Any] | None = None,
) -> tuple[str, list[Any]]:
    """Run the agent with the one active transcript and persist its new turn."""
    context = active_conversation if isinstance(active_conversation, list) else history
    if not isinstance(context, list):
        context = []

    try:
        answer = run_agent(message, context)
    except RuntimeError as error:
        # Show actionable API/model errors in the chat instead of a traceback.
        return f"⚠️ {error}", context

    updated_conversation = [
        *context,
        {"role": "user", "content": message},
        {"role": "assistant", "content": answer},
    ]
    return answer, updated_conversation


WELCOME_MESSAGE = (
    "Welcome! I'm your AI agent. Ask me anything, or ask me to check the time, "
    "calculate something, or analyze text. I'll use a tool when it helps."
)


def restore_active_conversation(saved_conversation: Any) -> list[dict[str, str]]:
    """Restore one browser-local conversation, or start with the welcome message."""
    if isinstance(saved_conversation, list):
        return saved_conversation
    return [{"role": "assistant", "content": WELCOME_MESSAGE}]


CUSTOM_CSS = """
.theme-toggle-row {
    display: flex;
    justify-content: flex-end;
    margin: 0 auto 0.5rem;
    max-width: 900px;
}

#theme-toggle {
    align-items: center;
    background: var(--background-fill-secondary);
    border: 1px solid var(--border-color-primary);
    border-radius: 999px;
    color: var(--body-text-color);
    cursor: pointer;
    display: inline-flex;
    height: 2.75rem;
    justify-content: center;
    padding: 0;
    transition: background-color 150ms ease, color 150ms ease;
    width: 2.75rem;
}

#theme-toggle:hover {
    background: var(--background-fill-primary);
}

#theme-toggle:focus-visible {
    outline: 2px solid var(--color-accent);
    outline-offset: 3px;
}

#theme-toggle svg {
    height: 1.25rem;
    width: 1.25rem;
}

html[data-app-theme="dark"] {
    color-scheme: dark;
    --body-background-fill: #0b1220;
    --body-text-color: #e5e7eb;
    --body-text-color-subdued: #a1a1aa;
    --background-fill-primary: #111827;
    --background-fill-secondary: #1f2937;
    --block-background-fill: #111827;
    --block-border-color: #374151;
    --border-color-primary: #374151;
    --input-background-fill: #111827;
    --input-border-color: #4b5563;
    --input-placeholder-color: #9ca3af;
    --button-primary-background-fill: #2563eb;
    --button-primary-background-fill-hover: #1d4ed8;
    --button-primary-text-color: #ffffff;
    --button-secondary-background-fill: #1f2937;
    --button-secondary-background-fill-hover: #374151;
    --button-secondary-text-color: #e5e7eb;
    --color-accent: #60a5fa;
}

html[data-app-theme="dark"],
html[data-app-theme="dark"] body,
html[data-app-theme="dark"] .gradio-container {
    background-color: #0b1220 !important;
    color: #e5e7eb;
}

html[data-app-theme="dark"] textarea,
html[data-app-theme="dark"] input {
    color-scheme: dark;
}

html[data-app-theme="dark"] .message.user {
    background: #1d4ed8 !important;
    border-color: #3b82f6 !important;
    color: #f8fafc !important;
}

html[data-app-theme="dark"] .message.user * {
    color: inherit !important;
}

/* Hide Gradio's built-in settings/theme menu; the in-page icon replaces it. */
footer {
    display: none !important;
}
"""

THEME_JS = """() => {
    const storageKey = "openrouter-first-agent-theme";
    const root = document.documentElement;
    const icons = {
        moon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.9 13A9 9 0 0 1 11 3.1 9 9 0 1 0 20.9 13Z"></path></svg>',
        sun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"></circle><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"></path></svg>'
    };

    const setTheme = (theme) => {
        root.dataset.appTheme = theme;
        const button = document.getElementById("theme-toggle");
        if (button) {
            const nextTheme = theme === "dark" ? "light" : "dark";
            button.innerHTML = theme === "dark" ? icons.sun : icons.moon;
            button.setAttribute("aria-label", `Switch to ${nextTheme} mode`);
            button.setAttribute("title", `Switch to ${nextTheme} mode`);
        }
    };

    let savedTheme = "light";
    try {
        savedTheme = localStorage.getItem(storageKey) || "light";
    } catch (error) {
        // The toggle still works for this page if browser storage is disabled.
    }
    setTheme(savedTheme === "dark" ? "dark" : "light");

    document.addEventListener("click", (event) => {
        const button = event.target.closest("#theme-toggle");
        if (!button) return;

        const nextTheme = root.dataset.appTheme === "dark" ? "light" : "dark";
        setTheme(nextTheme);
        try {
            localStorage.setItem(storageKey, nextTheme);
        } catch (error) {
            // Keep the in-page theme change even if browser storage is disabled.
        }
    });
}"""

with gr.Blocks() as demo:
    active_conversation = gr.BrowserState(
        default_value=None,
        storage_key="openrouter-first-agent-active-conversation-v1",
        secret="openrouter-first-agent-browser-storage-v1",
    )

    gr.HTML(
        """
        <div class="theme-toggle-row">
            <button id="theme-toggle" type="button" aria-label="Switch to dark mode"
                    title="Switch to dark mode">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
                     aria-hidden="true">
                    <path d="M20.9 13A9 9 0 0 1 11 3.1 9 9 0 1 0 20.9 13Z"></path>
                </svg>
            </button>
        </div>
        """,
        elem_classes=["theme-toggle-container"],
    )
    chat_interface = gr.ChatInterface(
        fn=chat,
        additional_inputs=[active_conversation],
        additional_outputs=[active_conversation],
        title="OpenRouter First Agent",
        description=(
            "A local AI agent that can use time, calculator, and text analysis tools."
        ),
        chatbot=gr.Chatbot(
            value=[{"role": "assistant", "content": WELCOME_MESSAGE}],
        ),
    )

    # Restore the visible transcript; the callback also reads the same
    # BrowserState directly instead of depending on ChatInterface's history.
    demo.load(
        fn=restore_active_conversation,
        inputs=active_conversation,
        outputs=chat_interface.chatbot_value,
        queue=False,
    )
    chat_interface.chatbot.clear(
        fn=lambda: [],
        inputs=None,
        outputs=active_conversation,
        queue=False,
    )


if __name__ == "__main__":
    # Render supplies PORT and requires the web server to bind to 0.0.0.0.
    # The fallback keeps the same local development URL and port.
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", "7860")),
        css=CUSTOM_CSS,
        js=THEME_JS,
    )
