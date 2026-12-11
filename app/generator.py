import json
import re
import httpx
from . import config, repo
from .schemas import CopyOutput, AgentError
from .validator import validar


def _txt(x):
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    return json.dumps(x, ensure_ascii=False)


def construir_contexto(inp, user_request=None):
    pr = inp.parsed_request
    ctx = inp.contexto_previo or {}
    return {
        "solicitud": user_request,
        "intencion": pr.intent if pr else "",
        "tema": pr.topic_or_item if pr else "",
        "periodo": pr.period if pr else None,
        "formato": pr.preferred_format if pr else None,
        "marca": ctx.get("AG-CTX") or {},
        "memoria": ctx.get("AG-MEM") or {},
        "estrategia": ctx.get("AG-EST") or {},
        "borrador": ctx.get("AG-BOR") or {},
        "copy_anterior": ctx.get("AG-COP") or {},
    }


def texto_permitido(contexto):
    return _txt(contexto)


def construir_prompt(contexto, reglas, plantilla, ctas, tags, correction):
    partes = [
        "Eres AG-COP, copywriter de redes sociales en español de Venezuela, tono comercial.",
        "Devuelve SOLO un JSON con las claves caption (string), hashtags (lista de strings) y cta (string).",
        "Usa exclusivamente datos presentes en CONTEXTO. No inventes precios, fechas, descuentos, productos, direcciones ni contactos.",
        "Si un dato no está en CONTEXTO, no lo menciones.",
        "Máximo %d caracteres en caption y %d hashtags." % (reglas.get("max_caption", 2200), reglas.get("max_hashtags", 15)),
    ]
    if reglas.get("palabras_prohibidas"):
        partes.append("Prohibido usar: " + ", ".join(reglas["palabras_prohibidas"]))
    if plantilla:
        partes.append("Estructura sugerida: " + plantilla.get("estructura", ""))
    if ctas:
        partes.append("CTAs de referencia: " + " | ".join(c["texto"] for c in ctas))
    if tags:
        partes.append("Hashtags candidatos: " + " ".join(tags))
    if correction:
        partes.append(
            "CORRECCIÓN: la versión anterior fue rechazada. Aplica solo estos cambios y conserva lo aprobado.\n"
            + _txt(correction)
        )
    partes.append("CONTEXTO:\n" + _txt(contexto))
    return "\n".join(partes)


def _extraer_json(texto):
    texto = texto.strip()
    texto = re.sub(r"^```(?:json)?|```$", "", texto, flags=re.M).strip()
    i, j = texto.find("{"), texto.rfind("}")
    if i < 0 or j < 0:
        raise ValueError("sin JSON")
    return json.loads(texto[i:j + 1])


def _llamar_gemini(prompt):
    if not config.GEMINI_API_KEY:
        raise AgentError("LLM_NOT_CONFIGURED", "GEMINI_API_KEY no configurada")
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % config.GEMINI_MODEL
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.7},
    }
    try:
        r = httpx.post(url, params={"key": config.GEMINI_API_KEY}, json=body, timeout=config.LLM_TIMEOUT_S)
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except httpx.TimeoutException:
        raise AgentError("LLM_TIMEOUT", "El modelo no respondió a tiempo")
    except httpx.HTTPStatusError as e:
        detalle = ""
        try:
            detalle = e.response.json().get("error", {}).get("message", "")[:200]
        except Exception:
            pass
        raise AgentError("LLM_ERROR", "Gemini respondió HTTP %d: %s" % (e.response.status_code, detalle))
    except Exception as e:
        raise AgentError("LLM_ERROR", "Fallo al llamar al modelo: %s" % type(e).__name__)


def _generar_stub(contexto, ctas, tags):
    tema = contexto.get("tema") or "nuestra propuesta"
    periodo = contexto.get("periodo")
    caption = "¡Atención! %s" % tema.capitalize()
    if periodo:
        caption += " " + periodo
    caption += "."
    return json.dumps({
        "caption": caption,
        "hashtags": tags[:5] or ["#Promo"],
        "cta": ctas[0]["texto"] if ctas else "Escríbenos",
    }, ensure_ascii=False)


def generar(inp, user_request=None):
    contexto = construir_contexto(inp, user_request)
    if not contexto["tema"] and not contexto["estrategia"] and not contexto["borrador"]:
        raise AgentError("INCOMPLETE_CONTEXT", "Contexto previo incompleto: faltan tema, AG-EST y AG-BOR")
    reglas = repo.reglas()
    intencion = contexto["intencion"] or "default"
    marca = contexto["marca"] if isinstance(contexto["marca"], dict) else {}
    tono = marca.get("tono") or "comercial"
    rubro = marca.get("rubro")
    plantilla = repo.plantilla(intencion, tono)
    ctas = repo.ctas(intencion)
    tags = repo.hashtags(rubro)
    permitido = texto_permitido(contexto) + " " + " ".join(c["texto"] for c in ctas) + " " + " ".join(tags)
    prompt = construir_prompt(contexto, reglas, plantilla, ctas, tags, inp.correction_payload)
    ultimo = "sin intentos"
    advertencias = []
    for intento in range(1, config.MAX_LLM_ATTEMPTS + 1):
        crudo = _generar_stub(contexto, ctas, tags) if config.LLM_MODE == "stub" else _llamar_gemini(prompt)
        try:
            salida = CopyOutput(**_extraer_json(crudo))
        except Exception as e:
            ultimo = "JSON del modelo inválido: %s" % type(e).__name__
            prompt += "\nTu respuesta anterior no cumplió el esquema JSON. Corrígelo."
            continue
        problemas = validar(salida, permitido, reglas)
        if not problemas:
            return salida, advertencias, plantilla
        ultimo = "; ".join(problemas)
        advertencias.append("intento %d: %s" % (intento, ultimo))
        prompt += "\nTu respuesta anterior violó estas reglas: %s. Corrígelas." % ultimo
    raise AgentError("VALIDATION_FAILED", "No se obtuvo un copy válido: " + ultimo)
