# Python AI Agent

A beginner-friendly local AI agent project inspired by the Hugging Face Agents
Course. It uses OpenRouter for model inference and Gradio for chat, with three
local tools: current time, safe arithmetic, and text statistics. The interface
starts with a welcome message and has an in-page sun/moon theme toggle; it does
not show suggested prompt examples.

🔗 Live Demo: https://python-ai-agent-jx4t.onrender.com/

## Features

- AI-powered conversational interface
- OpenRouter LLM integration
- Tool calling capabilities
- Think → Act → Observe → Final Answer workflow
- Current Time Tool
- Calculator Tool
- Text Analysis Tool
- Environment-based API key management
- Local and cloud deployment support

## Tech Stack

- Python
- OpenRouter API
- Gradio
- python-dotenv
- Render

## Folder structure

```text
openrouter-first-agent/
├── .env.example
├── .gitignore
├── README.md
├── agent.py
├── app.py
├── requirements.txt
└── tools.py
```

## Run locally

1. Open this folder in VS Code and open its terminal.
2. Create and activate a virtual environment:

   **Windows (PowerShell)**

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   **macOS / Linux**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to a new file named `.env` and replace its example value
   with your OpenRouter API key:

   ```text
   OPENROUTER_API_KEY=sk-or-v1-your-real-key
   ```

   Keep `.env` private; do not share it or commit it to source control.

5. Start the app:

   ```bash
   python app.py
   ```

6. Open the local URL printed by Gradio (normally
   `http://127.0.0.1:7860`) in your browser.

## Deploy to Render

This project includes a `render.yaml` Blueprint. To deploy it:

1. Push the project files to a GitHub repository.
2. In Render, choose **New → Blueprint**, connect that repository, and deploy
   the Blueprint.
3. When prompted, enter your OpenRouter key for `OPENROUTER_API_KEY`. Set it as
   a Render environment variable/secret; do not put it in `render.yaml` or
   commit it to GitHub.
4. Wait for the build and deploy to finish, then open the Render service URL.

The app listens on Render's assigned `PORT` and binds to `0.0.0.0`. The
Blueprint uses Render's free web-service plan. Free services can spin down when
idle, and their local filesystem is temporary. The app saves one active
conversation in the visitor's browser storage, so a refresh or Render restart
does not lose it in that same browser. It does not keep a server-side chat
history, provide an account-based history list, or sync conversations across
devices. Clearing the browser's site data resets the saved conversation.

## Quick testing without a `.env` file

In `agent.py`, replace the value of `OPENROUTER_API_KEY` in the clearly marked
quick-testing section with your key. A non-placeholder value from `.env` takes
precedence over the value in the source file. Do not put a real key in a file
you plan to publish.

If neither location contains a key, the chat displays a friendly setup message.

## Model selection

`agent.py` defaults to OpenRouter's `google/gemma-4-31b-it:free`, which
currently supports tool calling. This pins the same model across turns. Free
model availability can change; check the OpenRouter model catalog if it becomes
unavailable. To choose another model, change `OPENROUTER_MODEL` in `agent.py`
to its OpenRouter model ID, or set `OPENROUTER_MODEL` in your environment or
Render settings. Choose a model that supports OpenAI-compatible tool calling.

OpenRouter's free-model request quota applies across free models, not just one
model. Changing from one free model to another does not reset or bypass that
quota. Check OpenRouter's current limits for the daily allowance. Paid Qwen
models require credits; a Qwen model is not exempt from model/provider limits.

## How the agent works

1. **Think** — The model receives the user request and available tool
   descriptions, then decides whether a tool call is appropriate. The app does
   not request or reveal private chain-of-thought.
2. **Act** — If the model requests a tool, the agent dispatches only to the
   explicit local tool allowlist.
3. **Observe** — The tool result is sent back to the model as a tool message.
   The agent can repeat this loop up to five times.
4. **Final Answer** — The model uses the request and tool observations to
   produce a user-facing answer. The chat shows the real tool calls and their
   observations.

The calculator parses expressions into Python's abstract syntax tree and
evaluates only a small allowlist of arithmetic operators. It never uses
`eval()`.

The light/dark toggle changes the page in place and remembers the selection in
the browser's local storage. It does not reload the page.

The app also saves only the current conversation in browser storage and restores
it after refresh. On each request, it sends the full active conversation to the
model, so user-provided names and details can be used in follow-up answers. No
account or login is required. The conversation is local to that browser and
device; clearing the browser's site data removes it. Very long chats can still
eventually exceed the selected model's context limit.

## Tools

- **Current time** — Current time in an IANA timezone, such as `UTC` or
  `Asia/Tokyo`.
- **Calculator** — Basic arithmetic with parentheses, powers, and common
  arithmetic operators.
- **Text analysis** — Word count, character count (including spaces), and
  sentence count.

## Troubleshooting

- **Invalid API key / unauthorized:** Confirm that the `.env` file is named
  exactly `.env` and that the key is copied without quotes or extra spaces.
- **Rate limit reached:** Wait for the OpenRouter limit to reset, or choose
  another available model in `agent.py`.
- **Model/tool error:** Choose an OpenRouter model that is currently available
  to your account and supports tool calling.
- **Connection or timeout:** Check your network connection and try again.
- **Timezone not found:** Use a valid IANA timezone name, for example
  `Europe/Paris` or `America/Los_Angeles`.
