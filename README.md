# LLM Chatbot API

A learning project that connects a Python FastAPI service to Google's Gemini API. It accepts chat messages, keeps a bounded conversation history per session, and exposes endpoints suitable for Postman.

## Features

- Gemini responses through the official Google GenAI Python SDK.
- Session-based conversational context; pass the returned `session_id` on later requests.
- Bounded in-memory history (default: 20 messages) to limit prompt growth.
- Input validation, useful HTTP error responses, and health checks.
- Automated API tests that use a fake model and do not need a Gemini key.

## Requirements

- Python 3.10 or newer
- A Gemini API key for live model calls

## Run locally

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env       # PowerShell; on macOS/Linux use: cp .env.example .env
```

Put your key in `.env` as `GEMINI_API_KEY=...`. Keep `.env` private; it is excluded from Git. Start the server:

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/ui` for the browser chat interface or `http://127.0.0.1:8000/docs` for interactive API documentation. `GET /` returns API status, as requested in the Jira ticket. The interface calls the same `/chat` endpoint used by Postman. It saves conversation titles and displayed messages in this browser's local storage; select a title under **Recent** to reopen that conversation. Starting a new chat keeps older chats in the list. `GET /history/{session_id}` lets the UI restore a session transcript.

## API

### `GET /` and `GET /health`

`GET /` returns API status, while `/ui` serves the browser chat interface. `GET /health` reports that the API process is running; it does not make a paid model call. `GET /api` returns API service information.

### `POST /chat`

Request:

```json
{"message":"My name is Sam. What is 2 + 2?"}
```

Response:

```json
{"session_id":"server-generated-id","response":"Nice to meet you, Sam. 2 + 2 = 4."}
```

For the next message, send the same session ID:

```json
{"message":"What is my name?","session_id":"server-generated-id"}
```

Use a separate session ID for each conversation. The API's model context is process-local and temporary: it is lost when the server restarts and is not shared across multiple server workers. The browser keeps the visible transcript locally, but after a server restart an old transcript can be viewed without the API having its prior context.

### `POST /reset`

Request `{"session_id":"server-generated-id"}` to clear that session's history.

### `GET /history/{session_id}`

Returns recent user and assistant turns for a session. The browser uses this to restore a session transcript when available.

### Errors

- `422`: malformed request, blank message, or field outside allowed length.
- `503`: Gemini API key is not configured.
- `502`: Gemini request failed or returned no usable response.

## Postman walkthrough

1. Start Uvicorn and create a request to `GET http://127.0.0.1:8000/health`.
2. Send `POST http://127.0.0.1:8000/chat` with Body → raw → JSON and `{"message":"My name is Sam"}`.
3. Copy `session_id` from the response. Send another chat request with that ID and ask `{"message":"What is my name?","session_id":"..."}`.
4. Send `POST http://127.0.0.1:8000/reset` with `{"session_id":"..."}`.
5. Try `{}` or an empty message to see FastAPI's `422` validation response.

You can also import [`postman/LLM-Chatbot.postman_collection.json`](postman/LLM-Chatbot.postman_collection.json) into Postman. Run the requests in order; the first chat request saves its `session_id` as a collection variable for the follow-up and history requests.

## Run tests

```bash
pytest -q
```

The tests replace Gemini with a fake response generator, so they are deterministic and free of API calls.

## Project layout

```text
app/
  chatbot.py     Gemini SDK adapter
  config.py      environment settings
  main.py        FastAPI endpoints and validation
  memory.py      bounded session conversation history
  static/
    index.html   browser chat interface
tests/
  test_api.py    endpoint, memory, and validation tests
postman/
  LLM-Chatbot.postman_collection.json  ready-to-import API requests
.env.example     configuration template (no secret)
requirements.txt
```

## Learning notes

- **Tokens:** models split text into units called tokens; API limits and cost are commonly measured in tokens.
- **Embeddings:** learned numeric vectors represent semantic relationships between tokens or text passages.
- **Transformers:** neural network architecture that processes token representations and predicts likely next tokens.
- **Attention:** lets the model weigh relevant parts of the current input and prior context when generating each token.
- **Context window:** the input and generated tokens available in one model call. This demo sends recent turns again on every request; it does not preserve hidden model state.
- **Conversational memory:** this app stores recent user/assistant text by session ID and supplies it as context. It is volatile in-memory storage for demonstration; production systems should consider persistent storage, authentication, privacy, retention, and per-user access controls.

## GitHub delivery

Initialize Git in this folder, review that `.env` is not staged, then commit and push the source and README to a repository you create on GitHub. Never commit an actual API key.
