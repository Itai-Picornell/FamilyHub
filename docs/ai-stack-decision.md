# Decisión — Stack de IA del bot

> Estado: **decidido**. Revisar en Fase 6 si los resúmenes o explicaciones de anomalías se quedan cortos.

## Contexto

Family Hub necesita dos capacidades de IA:

1. **Comprensión de lenguaje natural en español + ejecución de acciones** ("compré pan, 6€ en Mercadona" → `register_expense(...)`).
2. **Transcripción de audio en español** (notas de voz de Slack → texto que llega al LLM).

El objetivo de coste del proyecto entero es **<5€/mes**.

## Decisión

| Capacidad | Servicio elegido |
|---|---|
| **LLM + tool use** | **Bedrock — Claude Haiku 3.5** |
| **Transcripción de voz** | **Amazon Transcribe (batch)** — *decisión revisada, ver abajo* |

## Coste mensual estimado (50 mensajes/día, 20% por voz de ~15s)

| Servicio | Coste |
|---|---|
| Bedrock Claude Haiku 3.5 | ~$0.57 (≈ 0,52€) |
| Amazon Transcribe | uso real bajo → **dentro del free tier (60 min/mes, 12 meses) ≈ 0€** |
| **Total stack IA** | **≈ 0,52€/mes** (primer año) |

## Alternativas consideradas y descartadas

### LLM

| Alternativa | Por qué no |
|---|---|
| **Claude Sonnet 4.5** | 12x más caro que Haiku ($3 / $15 por 1M tokens vs $0.25 / $1.25). El coste mensual sería ~$6.75 — por encima del objetivo total del proyecto. La mejora de calidad NO se nota en las tareas del 95% del bot (registrar, consultar, extraer slots). Se reevaluará en Fase 6 si los resúmenes semanales o las explicaciones de anomalías se quedan flojos. |
| **Claude Opus 4.1** | $15 / $75 por 1M. ~$34/mes. Calidad fantástica pero brutal de caro para un proyecto familiar. |
| **Nova Lite / Nova Micro** | 5-8x más baratos que Haiku. Soportan tool use. Descartados por menor madurez en español con flujos complejos y menos ejemplos / debugging info disponible. Posible vuelta atrás si Haiku sale muy caro tras 3 meses de uso real. |
| **Amazon Lex** | Modelo de intents + slots, no LLM. Obliga a definir manualmente 19 intents (uno por tool) con utterances en español. Pierde la conversación libre. Aunque el free tier del primer año cubriría el coste, **rebajaría la experiencia del bot drásticamente**. |
| **Amazon Connect** | Es un contact center (IVR telefónico). El canal de Family Hub es Slack, no llamadas. No aplica. |
| **OpenAI GPT-4o-mini / GPT-4.1** | Calidad comparable a Haiku, similar precio. Descartado para mantener todo en AWS (un solo proveedor, IAM nativo, sin gestionar un secret extra de OpenAI más allá de Whisper). |

### Transcripción

> **Decisión revisada.** El plan inicial era Whisper por precio/min. Se cambió a
> **Amazon Transcribe** por: (1) **uso real muy bajo** → entra en el free tier
> (60 min/mes, 12 meses) ≈ 0€; (2) **todo AWS, sin clave de OpenAI** → un secret
> externo menos que gestionar y rotar; (3) coherencia de portfolio (stack 100% AWS,
> IAM nativo). El mayor precio/min de Transcribe deja de importar cuando el volumen
> cabe en el free tier. Implementado en **batch** (no streaming) para no añadir
> dependencias externas: todo con boto3.

| Alternativa | Por qué no |
|---|---|
| **OpenAI Whisper API** | Más barato por minuto ($0.006 vs $0.024), pero **sin free tier** y obliga a gestionar una clave de OpenAI (secret externo). Con nuestro volumen bajo, Transcribe sale gratis y mantiene todo en AWS. |
| **Transcribe streaming** | Menor latencia (tiempo real), pero requiere el SDK async `amazon-transcribe` (dependencia externa). El batch con boto3 (~20-40s) sobra para un bot familiar. |
| **Bedrock Nova Sonic** | Modelo voice-to-voice nativo de AWS. Demasiado nuevo, caro y orientado a conversación en tiempo real (no nuestro caso). |

## Estrategia de revisión

- **Después de Fase 2** (primeras 2-4 semanas de uso real): medir si Haiku 3.5 acierta en ≥95% de los intents que el usuario manda. Si no, escalar a Sonnet en el dispatcher.
- **Fase 6** (anomalías y resúmenes): valorar implementar **routing** — Haiku para el día a día, Sonnet solo para resúmenes semanales y explicaciones complejas. Coste extra estimado: ~0,30€/mes.

## Implementación

- Modelo Bedrock configurado en `lambdas/family-hub-slack-bot/lambda_function.py` como `BEDROCK_MODEL_ID`.
- Transcripción en `lambdas/family-hub-slack-bot/transcribe.py` (boto3, batch): audio → S3 `family-hub-uploads` → `StartTranscriptionJob` (`es-ES`) → poll → texto. Sin dependencias externas ni clave de OpenAI.
- Sin abstracción / port — llamada directa al SDK. Cambiar de servicio es modificar un módulo.
