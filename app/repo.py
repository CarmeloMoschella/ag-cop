from .db import get_db


def reglas():
    doc = get_db().reglas_antialucinacion.find_one({"activa": True}, {"_id": 0})
    return doc or {}


def plantilla(intencion, tono):
    col = get_db().plantillas_copy
    for q in (
        {"intencion": intencion, "tono": tono},
        {"intencion": intencion},
        {"intencion": "default"},
    ):
        doc = col.find_one(q, {"_id": 0})
        if doc:
            return doc
    return None


def ctas(intencion, limite=3):
    col = get_db().ctas
    docs = list(col.find({"intencion": {"$in": [intencion, "default"]}}, {"_id": 0}).limit(limite))
    return docs


def hashtags(rubro, temporada=None, limite=8):
    flt = {"rubro": {"$in": [rubro, "general"]}} if rubro else {"rubro": "general"}
    docs = list(get_db().hashtags_banco.find(flt, {"_id": 0}).sort("peso", -1).limit(limite * 2))
    if temporada:
        docs.sort(key=lambda d: (d.get("temporada") != temporada, -d.get("peso", 0)))
    return [d["tag"] for d in docs][:limite]


def guardar_ejecucion(doc):
    try:
        get_db().ejecuciones_cop.insert_one(doc)
    except Exception:
        pass
