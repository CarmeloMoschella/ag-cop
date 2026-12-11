import time
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from . import config, repo
from .db import ping
from .schemas import InvokeRequest, AgentError
from .generator import generar

app = FastAPI(title="AG-COP", version=config.AGENT_VERSION)


@app.get("/health")
def health():
    try:
        ping()
        return {"status": "ok", "agent_id": "AG-COP", "version": config.AGENT_VERSION, "db": "up"}
    except Exception:
        return {"status": "ok", "agent_id": "AG-COP", "version": config.AGENT_VERSION, "db": "down"}


def _error(message, code="ERROR"):
    return JSONResponse(status_code=200, content={"status": "error", "agent_id": "AG-COP", "code": code, "message": message})


@app.post("/invoke")
async def invoke(request: Request):
    t0 = time.time()
    try:
        raw = await request.json()
    except Exception:
        return _error("Cuerpo no es JSON válido", "BAD_JSON")
    if not isinstance(raw, dict):
        return _error("El cuerpo debe ser un objeto JSON", "BAD_JSON")
    try:
        req = InvokeRequest(**raw)
    except ValidationError as e:
        return _error("Request inválido: " + "; ".join("%s: %s" % (".".join(map(str, x["loc"])), x["msg"]) for x in e.errors()[:3]), "BAD_REQUEST")

    inp = req.resolved()
    if req.iteration > 1 and inp.correction_payload is not None and not isinstance(inp.correction_payload, dict):
        return _error("correction_payload mal formado", "BAD_CORRECTION")

    doc = {
        "execution_id": req.execution_id,
        "iteration": req.iteration,
        "entrada": raw,
        "creado_en": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    try:
        salida, advertencias, plantilla = generar(inp, req.user_request)
    except AgentError as e:
        doc.update({"estado": "error", "error": {"code": e.code, "message": e.message}, "latencia_ms": int((time.time() - t0) * 1000)})
        repo.guardar_ejecucion(doc)
        return _error(e.message, e.code)
    except Exception as e:
        doc.update({"estado": "error", "error": {"code": "INTERNAL", "message": type(e).__name__}, "latencia_ms": int((time.time() - t0) * 1000)})
        repo.guardar_ejecucion(doc)
        return _error("Error interno de AG-COP: " + type(e).__name__, "INTERNAL")

    data = salida.model_dump()
    doc.update({
        "estado": "completed",
        "salida": data,
        "advertencias": advertencias,
        "plantilla": plantilla.get("id") if plantilla else None,
        "correccion_aplicada": inp.correction_payload is not None,
        "latencia_ms": int((time.time() - t0) * 1000),
    })
    repo.guardar_ejecucion(doc)
    return {
        "status": "completed",
        "agent_id": "AG-COP",
        "output": data,
        "data": data,
        "data_sources": ["AG-EST", "AG-BOR", "AG-CTX", "AG-MEM", "mongodb:plantillas_copy", "mongodb:hashtags_banco", "mongodb:ctas"],
        "warnings": advertencias,
    }
