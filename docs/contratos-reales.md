# Contratos reales del orquestador (AG-ORQ)

Fuente: repo `diego-hdz34/Retail-Content-Factory` (clonado en `referencia/`, commit `5447986`). Se leyeron `AG-ORQ-Main`, `ORQ-IA-Ciclo-Correcion`, `ORQ-IA-Parser-Guardrail`, `ORQ-IA-Redactor-Cierre`, `sql/00_esquema_orq.sql` y `readme.md`.

## 1. Stack del orquestador
- n8n (Docker, túnel Pinggy), WhatsApp Cloud API como canal, Supabase Postgres (esquema `orq`), Gemini 2.5 Flash para parser y redactor.
- Invoca a los agentes con un nodo HTTP Request `POST` al `endpoint_url` registrado, con `timeout` = `timeout_ms` de la fila.

## 2. Cómo se invoca a un agente
Tabla real: `orq.registro_agentes` (`agent_id`, `nombre`, `endpoint_url`, `timeout_ms`, `max_reintentos`, `orden_paso`, `estado`, `version`, `contract_version`, `actualizado_en`).
- El orquestador lee `WHERE orden_paso IS NOT NULL ORDER BY orden_paso`.
- Un agente está disponible si `estado = 'activo'` y `endpoint_url` no es vacío. Si no, falla con `AGENT_UNAVAILABLE`.
- AG-COP ya existe en la tabla con `orden_paso = 5`, `estado = 'inactivo'`. Hay que hacer `UPDATE`, no `INSERT`.

### Body real que recibe AG-COP (POST)
```json
{
  "contract_version": "1.0",
  "execution_id": "EXE-0001",
  "step": 5,
  "iteration": 1,
  "agent_id": "AG-COP",
  "business_profile_id": "BP-001",
  "user_request": "texto original de WhatsApp",
  "input": {
    "parsed_request": {
      "intent": "...",
      "topic_or_item": "...",
      "period": null,
      "preferred_format": null,
      "business_profile_id": "BP-001"
    },
    "contexto_previo": {
      "AG-CTX": {}, "AG-MEM": {}, "AG-EST": {}, "AG-BOR": {}
    },
    "correction_payload": null
  },
  "sent_at": "2026-12-11T00:00:00.000Z"
}
```
`contexto_previo[agent_id]` es el `output` de cada agente (si la respuesta trae `output` objeto) o la respuesta completa. En iteración 2 también viene `AG-COP` (salida anterior) y `AG-AUD` (veredicto).

### Respuesta que acepta el orquestador (nodo "Evaluar Respuesta y Contrato (F6)")
- Falla si: error HTTP/timeout, cuerpo vacío o no objeto, o `status` presente y distinto de `completed` / `rejected`.
- Falla si la respuesta trae la clave `error` (cualquier valor truthy). El mensaje se toma de `error.message` o `message`.
- Éxito: se guarda `resp.output` si es objeto; si no, `resp` completa. Campos opcionales leídos: `data_sources` (array), `warnings` (array).
- Reintentos: si falla y `intento_actual <= max_reintentos` reenvía el mismo payload; luego marca `fallida` y notifica al usuario.
- Se registra cada paso en `orq.traza_pasos` (`input_recibido`, `output_generado`, `fuentes_consultadas`, `warnings`, estado `completed|failed`).

## 3. `correction_payload` (lo envía el orquestador tras AG-AUD, no AG-AUD directo)
Se construye en `ORQ-IA-Ciclo-Correcion` a partir de la salida de AG-AUD:
```json
{
  "previous_verdict": "RECHAZADO",
  "score": 62,
  "hallazgos": ["..."],
  "checks_fallidos": [{ "resultado": "FALLA", "...": "..." }]
}
```
- AG-AUD debe devolver: `veredicto` (`APROBADO`|`RECHAZADO`), `score`, `hallazgos[]`, `checks[]` (cada uno con `resultado`), `return_to` (`AG-EST`|`AG-BOR`|`AG-COP`, por defecto `AG-COP`), y si aprueba `approval_id` y `content_hash`.
- Tope: `MAX_CORRECTIONS = 2`. Iteraciones 1, 2 y 3. Si `iteration > 2` y rechaza, escala a humano (`escalada`).
- En un retry el pipeline salta al `orden_paso` del `target_agent` con `iteration + 1` y sigue hacia adelante (AG-COP → AG-AUD). Por tanto AG-COP puede recibir `iteration` 2 y 3.
- La forma de los elementos de `hallazgos` y `checks` la define AG-AUD (otro equipo); tratarlos como `string | objeto` libre.

## 4. Salidas de AG-CTX, AG-MEM, AG-EST y AG-BOR
**No están en el repo.** No hay código ni ejemplos de esos agentes (la búsqueda de sus ids solo aparece en el SQL del catálogo). Hay que pedirlos a los otros equipos o capturarlos de `orq.traza_pasos.output_generado` cuando corran. Mientras tanto AG-COP debe leer esos contextos de forma tolerante.

## 5. Diferencias con la guía de integración (`CONTEXT.md`) y el `readme.md`

| Tema | CONTEXT.md / readme | Código real | Impacto |
|---|---|---|---|
| Envoltorio del request | campos planos (`parsed_request`, `contexto_previo`, `correction_payload` en la raíz) | anidados bajo `input`; además `contract_version`, `step`, `agent_id`, `user_request`, `sent_at` | Leer `body.input.*` (aceptar también raíz por tolerancia) |
| Estado de éxito | `"status": "ok"` | solo `completed` o `rejected`; `ok` se trata como contrato inválido (F6) y falla | **Crítico**: responder `"status": "completed"` |
| Error controlado | `{"status":"error","message":...}` | `status: error` también cae en contrato inválido y reintenta (hasta `max_reintentos`), luego aborta | Aceptable para errores reales, pero cada reintento reejecuta AG-COP |
| Datos de salida | `data: {caption, hashtags, cta}` | se guarda `resp.output` si existe; si no, toda la respuesta | Devolver `output` con `caption/hashtags/cta`; AG-AUD y AG-PUB lo leerán de `contexto_previo["AG-COP"]` |
| Campos de `parsed_request` | iguales (`intent, topic_or_item, period, preferred_format, business_profile_id`) | idem (parser real) | `readme.md` muestra otro esquema en español (`objetivo_comercial`, …) que **no** es el real |
| Tabla de registro | `orq.registro_agentes` con `endpoint_invoke`, `endpoint_health` | existe `endpoint_url` único; sin columna de health; el `readme` habla de `orq.agentes` con `endpoint_invoke/endpoint_health` | Registrar `endpoint_url` (la URL de `/invoke`). El health solo para nosotros/demo |
| Alta del agente | INSERT | fila AG-COP ya sembrada inactiva | `UPDATE ... SET endpoint_url, estado='activo'` |
| `intent` | "promocionar", "informar" | libre, lo genera Gemini (el prompt no restringe valores) | Los bancos de plantillas deben mapear intents por similitud y tener `default` |
| `iteration` | 1 o 2 | hasta 3 | Soportar iteración 3 |
| Entrada de AG-AUD en el ciclo | — | `AG-ORQ-Main` pasa `aud_output` = `agente_output` de AG-AUD (mapeado, línea 427) | Sin diferencia; AG-AUD debe devolver `veredicto` en la raíz de su `output` |

## 6. Pendientes a confirmar con otros equipos
1. Forma real de salida de AG-CTX, AG-MEM, AG-EST, AG-BOR.
2. Que AG-AUD lea el copy desde `contexto_previo["AG-COP"]` (`caption`, `hashtags`, `cta`).
3. Dónde se despliega la URL pública (el orquestador corre en Docker local con Pinggy: nuestra URL debe ser alcanzable desde ahí).
