# Deployment Environment Variables — Bowtie Risk Analytics

**Critical:** The security fixes applied in the April 2026 audit are
code-complete but opt-in via environment variables. Without setting
these correctly at deploy time, several critical security fixes
are NOT activated.

---

## Required at Deployment (Non-Negotiable)

These must be set. Without them the application either won't start
or will run in an insecure state.

| Variable | Required | Description | Example |
|---|---|---|---|
| `BOWTIE_API_KEY` | YES (prod) | Activates C-02 API key auth. Without this, all endpoints are unauthenticated. Set to any strong random string. | `your-strong-random-key-here` |
| `CORS_ALLOWED_ORIGINS` | YES (prod) | Configures C-01 CORS restriction. Without this, only `https://bowtie.gnsr.dev` and `http://localhost:3000` can call your API from a browser. Set to your frontend domain. | `https://yourdomain.com` |

---

## Optional but Recommended

| Variable | Default | Description | Example |
|---|---|---|---|
| `BOWTIE_ENABLE_DOCS` | `false` | Set to `true` only in local dev to enable `/docs` and `/redoc`. Never set true in production. | `false` |
| `ANTHROPIC_API_KEY` | — | Only needed for `/narrative-synthesis`. Without this, that endpoint returns 503 and the rest of the API works. | `sk-ant-...` |
| `OPENAI_API_KEY` | — | Only needed with `--provider openai`. Not required. | `sk-...` |
| `GEMINI_API_KEY` | — | Only needed with `--provider gemini`. Not required. | `AIza...` |

---

## How to Set These

### Local Development (WSL)

Copy the example file and fill in values:

```bash
cp .env.example .env
nano .env
```

Your `.env` should look like:

```env
# Only for /narrative-synthesis
ANTHROPIC_API_KEY=sk-ant-your-key-here

# Leave these unset in local dev — auth is off and http://localhost:3000 is allowed by default
# BOWTIE_API_KEY=
# CORS_ALLOWED_ORIGINS=

# Enable API docs locally
BOWTIE_ENABLE_DOCS=true
```

### Production Server (Docker Compose)

**Never commit `.env` to git.** `docker-compose.yml` reads the settings from a `.env` file on the server:

```bash
cp .env.example .env
# Edit .env on the server with production values

# Then:
docker compose up --build -d
```

---

## Generating a Strong API Key

Run this on your server to generate `BOWTIE_API_KEY`:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Copy the output. That's your key. Store it somewhere safe.
Anyone who has this key can call your API.

---

## Verify Security Is Active After Deploy

After deploying, run these checks to confirm the security fixes
are actually activated:

```bash
# 1. Confirm auth is enforced (should return 401)
curl -s -o /dev/null -w "%{http_code}" http://localhost/api/apriori-rules
# Expected: 401 (if BOWTIE_API_KEY is set; /health never asks for a key)

# 2. Confirm auth works with key (should return 200)
curl -s -o /dev/null -w "%{http_code}" \
  -H "X-API-Key: your-strong-random-key" \
  http://localhost/api/apriori-rules
# Expected: 200

# 3. Confirm docs are disabled (should return 404)
curl -s -o /dev/null -w "%{http_code}" http://localhost/api/docs
# Expected: 404

# 4. Confirm rate limiting is active on /explain-cascading
# (send 20 rapid requests without a body)
for i in {1..20}; do
  curl -s -o /dev/null -w "%{http_code}\n" \
    -H "X-API-Key: your-strong-random-key" \
    -X POST http://localhost/api/explain-cascading
done
# Expected: 422 at first (no body), 429 once the limit is reached

# 5. Confirm security headers are present
curl -I -H "X-API-Key: your-strong-random-key" \
  http://localhost/api/health | grep -E "X-Frame|X-Content|Content-Security"
# Expected: headers present
```

---

## What Happens If You Forget

| Missing Variable | Consequence |
|---|---|
| `BOWTIE_API_KEY` not set | All endpoints unauthenticated. |
| `CORS_ALLOWED_ORIGINS` not set | Only `https://bowtie.gnsr.dev` and `http://localhost:3000` can call your API from a browser. |
| `BOWTIE_ENABLE_DOCS=true` in prod | Your full API schema is publicly browsable. |
| `ANTHROPIC_API_KEY` not set | `/narrative-synthesis` returns 503. The rest of the API works. |

---

## Security Fixes Reference (April 2026 Audit)

These are the fixes that depend on the env vars above:

| Fix ID | What It Does | Activated By |
|---|---|---|
| C-01 | CORS restricted to configured origins | `CORS_ALLOWED_ORIGINS` |
| C-02 | API key authentication | `BOWTIE_API_KEY` |
| C-03 | nginx rate limiting (30r/s general, 2r/s /explain) | Behind the nginx of this repository (T1 in `DEPLOY.md`) |
| H-01 | Generic error messages | Always active — code change |
| H-02 | Security headers (CSP, X-Frame-Options, etc.) | Behind the nginx of this repository (T1 in `DEPLOY.md`; T2 has no CSP) |
| H-03 | Container runs as non-root | Always active — Dockerfile |
| H-04 | API docs disabled by default | `BOWTIE_ENABLE_DOCS=false` (default) |
| M-01 | Input field length/range validation | Always active — schema change |
| none | Limits: 100 KB for a request, 50 barriers for a scenario (added December 2026) | Always active (code change) |
| M-02 | Health endpoint info stripped | Always active — code change |
| M-05 | Next.js upgraded (DoS CVE fixed) | Always active — package upgrade |
