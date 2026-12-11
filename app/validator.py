import re
from .schemas import CopyOutput

_NUM = re.compile(r"\d+(?:[.,]\d+)?\s*%?")


def _numeros(texto):
    return {m.group(0).replace(" ", "").replace(",", ".") for m in _NUM.finditer(texto or "")}


def validar(salida: CopyOutput, permitido: str, reglas: dict):
    problemas = []
    texto = salida.caption + " " + salida.cta
    bajo = texto.lower()
    for p in reglas.get("palabras_prohibidas", []):
        if p.lower() in bajo:
            problemas.append("palabra prohibida: " + p)
    mx = reglas.get("max_caption", 2200)
    if len(salida.caption) > mx:
        problemas.append("caption excede %d caracteres" % mx)
    mh = reglas.get("max_hashtags", 15)
    if len(salida.hashtags) > mh:
        problemas.append("exceso de hashtags")
    extras = _numeros(texto) - _numeros(permitido)
    if extras:
        problemas.append("cifras no presentes en el contexto: " + ", ".join(sorted(extras)))
    return problemas
