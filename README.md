# Simple Finance GenAI API

A responsive personal-finance portfolio with an AI chat assistant, powered by FastAPI and OpenRouter's free NVIDIA Nemotron 3 Ultra model.

## Run with Docker Compose

1. Add your OpenRouter API key inside .env file. Create a key at [openrouter.ai/keys](https://openrouter.ai/keys).
2. From this folder, run:

   ```powershell
   docker compose up --build
   ```

3. Open [http://localhost:8000](http://localhost:8000). Stop the app with `Ctrl+C`; run `docker compose down` to remove the container.

The configured model is `nvidia/nemotron-3-ultra-550b-a55b:free`. To choose another OpenRouter model, change `OPENROUTER_MODEL` in `.env`. The API key stays on the server and is not included in browser code.

## Run locally

Requires Python 3.11 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Add your key to .env, then load the values into this PowerShell session:
Get-Content .env | ForEach-Object {
  if ($_ -match '^([^#=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process') }
}
uvicorn app.main:app --reload
```

Visit [http://localhost:8000](http://localhost:8000); interactive API documentation is at [http://localhost:8000/docs](http://localhost:8000/docs).

## API

- `GET /health` — liveness check
- `POST /api/chat` — send up to 20 conversation messages (each up to 12,000 characters; the website limits user prompts to 4,000)

Example request:

```json
{
  "messages": [
    { "role": "user", "content": "How can I start a monthly budget?" }
  ]
}
```

The response contains a `reply` and the `model` used. Configure the following environment variables:

| Variable | Purpose | Default |
| --- | --- | --- |
| `OPENROUTER_API_KEY` | Server-side API key from OpenRouter | unset |
| `OPENROUTER_MODEL` | OpenRouter model ID | `nvidia/nemotron-3-ultra-550b-a55b:free` |
| `OPENROUTER_SITE_URL` | Optional URL sent as OpenRouter's `HTTP-Referer` | unset |

## Tests

```powershell
pip install -r requirements-dev.txt
pytest
```

The assistant provides financial education, not personalized investment, tax, or legal advice. Avoid entering sensitive account or identity details in chat.
