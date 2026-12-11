# AG-COP

Agente Copywriter (paso 5) de Retail Content Factory. FastAPI + MongoDB Atlas + Gemini.

## Ejecución local
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env
export $(grep -v '^#' .env | xargs)
.venv/bin/python scripts/seed.py
.venv/bin/uvicorn app.main:app --port 8000
```

## Pruebas
```
.venv/bin/pip install pytest mongomock
.venv/bin/pytest -q
```

## Endpoints
- `GET /health`
- `POST /invoke`

Contratos reales del orquestador: `docs/contratos-reales.md`.
