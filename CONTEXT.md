# CONTEXT: AG-COP (Copywriter) - Proyecto 02 Retail Content Factory

Materia: Tópicos Especiales para la Gestión de Datos (UCAB). Entrega en Canvas: **14/12/2026**, antes de las defensas. La versión en Canvas es la entrega oficial.

Nuestro rol: equipo que desarrolla **AG-COP** (Paso 5 del pipeline). El orquestador (AG-ORQ) lo desarrolla otro equipo. Repo del orquestador: https://github.com/diego-hdz34/Retail-Content-Factory

## Instrucciones para la sesión
- Idioma: español. Comunicación concisa y directa.
- Código sin comentarios.
- Primera tarea: leer el repo del orquestador y extraer (a) el JSON de salida real de AG-CTX, AG-MEM, AG-EST y AG-BOR, (b) el esquema de `correction_payload` que envía AG-AUD, (c) el esquema de `orq.registro_agentes` y cómo se invoca a cada agente, (d) stack usado. Resumirlo en `docs/contratos-reales.md` y marcar diferencias con la guía de integración.
- AG-COP vive en una carpeta/repo propio; el repo del orquestador se usa solo como referencia.

## Rúbrica (20 pts)
1. Selección y justificación del motor NoSQL: 5
2. Diseño del esquema y modelado de datos: 5
3. Implementación, carga de datos e integración: 4
4. Auditoría técnica (The Why & Stress Test): 4
5. Informe de criterio e ingeniería de prompts: 2

## Entregables de nuestro equipo
1. Ficha Técnica del Agente (PDF): arquitectura, modelo de datos, entradas, salidas, esquemas JSON, reglas anti-alucinación, manejo de errores.
2. Código o flujo (.ZIP): fuente + instrucciones de ejecución.
3. Scripts y datos de ejemplo: estructura de datos, tablas/colecciones, consultas.
4. Matriz de pruebas (PDF o Excel): mínimo 10 casos con resultado esperado y obtenido.
5. Bitácora de uso de IA (PDF): prompts, resultados, validaciones, decisiones.
6. Presentación de defensa (PPTX): arquitectura, decisiones de diseño, demo, resultados, limitaciones.

Mapeo: criterios 1 y 2 -> ficha técnica + scripts/datos + defensa. Criterio 3 -> ZIP + scripts + endpoint registrado. Criterio 4 -> matriz de pruebas + defensa. Criterio 5 -> bitácora.

## Pipeline oficial (AG-ORQ invoca por HTTP POST según `orden_paso`)
1. AG-CTX contexto de negocio
2. AG-MEM memoria histórica
3. AG-EST estrategia de contenido
4. AG-BOR borrador / visual / estructura base
5. **AG-COP copywriting y adaptación final de texto/hashtags (nosotros)**
6. AG-AUD auditoría de calidad, marca y cumplimiento
7. AG-PUB publicación

## Requisitos técnicos obligatorios
- Endpoint HTTP/HTTPS público, POST con `Content-Type: application/json`.
- SLA: responder en menos de 30000 ms. Si excede, AG-ORQ reintenta hasta 2 veces y aborta.
- Health check: ruta GET que devuelve 200 cuando está operativo.
- Registrar en Supabase `orq.registro_agentes`: `endpoint_invoke`, `endpoint_health`, `estado = 'activo'`.

## Contrato de entrada (body del POST)
```json
{
  "execution_id": "EXE-0001",
  "business_profile_id": "BP-001",
  "iteration": 1,
  "parsed_request": {
    "intent": "promocionar",
    "topic_or_item": "20% de descuento",
    "period": "este fin de semana",
    "preferred_format": null,
    "business_profile_id": "BP-001"
  },
  "contexto_previo": {
    "AG-CTX": {},
    "AG-MEM": {},
    "AG-EST": {},
    "AG-BOR": {}
  },
  "correction_payload": null
}
```
- AG-COP lee `contexto_previo["AG-EST"]` y `contexto_previo["AG-BOR"]` (y puede usar AG-CTX y AG-MEM para marca y tono).
- `iteration: 2` llega con `correction_payload` cuando AG-AUD rechaza y `target_agent` es AG-COP. Esquema exacto pendiente de confirmar en el repo.

## Contrato de salida de AG-COP
```json
{
  "status": "ok",
  "agent_id": "AG-COP",
  "data": {
    "caption": "Texto principal de la publicación...",
    "hashtags": ["#Oferta", "#FinDeSemana"],
    "cta": "Visítanos hoy"
  }
}
```
Error controlado:
```json
{ "status": "error", "message": "Descripción clara del fallo interno" }
```
La respuesta HTTP 200 siempre debe ser un JSON no vacío con `status`.

## Diseño propuesto (a validar)
- API: FastAPI (o el stack del orquestador si es otro) con `POST /invoke` y `GET /health`.
- LLM para generar el copy, con salida JSON validada con Pydantic y reintento interno si falla el esquema. Timeout interno por debajo de 25 s.
- Motor NoSQL propio (MongoDB o Firestore; decisión y justificación pendientes, vale 5 pts). Colecciones candidatas:
  - `plantillas_copy` por intención (promocionar, informar, etc.) y tono
  - `hashtags_banco` por rubro y temporada
  - `ctas` por intención
  - `reglas_antialucinacion` (palabras/claims prohibidos, longitudes, precios no inventados)
  - `ejecuciones_cop` (execution_id, iteration, entrada, salida, latencia, correcciones)
- Reglas anti-alucinación: usar solo datos presentes en `contexto_previo` y `parsed_request`; no inventar precios, fechas, descuentos ni productos; validar la salida contra esas reglas antes de responder.
- Manejo de errores: contexto previo incompleto, JSON del LLM inválido, timeout, correction_payload mal formado -> `status: error` con mensaje claro.
- Iteración 2: aplicar solo lo que pide `correction_payload`, conservar lo aprobado.

## Preguntas abiertas
1. Salidas reales de AG-EST y AG-BOR (pendiente leer repo).
2. Esquema de `correction_payload`.
3. Stack, LLM y dónde se despliega la URL pública.
4. Motor NoSQL: ¿elegido ya o lo decidimos?
5. Redes destino: ¿solo Instagram?
6. Idioma y registro: asumido español de Venezuela, tono comercial.
7. Tamaño del equipo y reparto de entregables.

## Plan (hoy vie 11 -> lun 14)
- Vie 11: leer repo, fijar contratos reales, elegir NoSQL, esqueleto del servicio con `/invoke` y `/health`, scripts de colecciones y datos semilla.
- Sáb 12: generación con LLM, validaciones anti-alucinación, iteración 2, despliegue, registro en `orq.registro_agentes`, prueba de integración con el orquestador.
- Dom 13: matriz de pruebas (10+ casos con esperado vs obtenido), ficha técnica, bitácora de IA, ZIP.
- Lun 14: presentación PPTX, revisión final contra la rúbrica, subida a Canvas.
