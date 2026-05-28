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
| **Transcripción de voz** | **OpenAI Whisper API** |

## Coste mensual estimado (50 mensajes/día, 20% por voz de ~15s)

| Servicio | Coste |
|---|---|
| Bedrock Claude Haiku 3.5 | ~$0.57 (≈ 0,52€) |
| OpenAI Whisper | ~$0.45 (≈ 0,40€) |
| **Total stack IA** | **≈ 0,92€/mes** |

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

| Alternativa | Por qué no |
|---|---|
| **Amazon Transcribe** | $0.024/min, 4x más caro que Whisper ($0.006/min). Calidad en español ligeramente inferior según benchmarks 2025. Mayor latencia. La ventaja teórica de "todo en AWS" no compensa. |
| **Bedrock Nova Sonic** | Modelo voice-to-voice nativo de AWS. Demasiado nuevo, caro y orientado a conversación en tiempo real (no nuestro caso). |

## Estrategia de revisión

- **Después de Fase 2** (primeras 2-4 semanas de uso real): medir si Haiku 3.5 acierta en ≥95% de los intents que el usuario manda. Si no, escalar a Sonnet en el dispatcher.
- **Fase 6** (anomalías y resúmenes): valorar implementar **routing** — Haiku para el día a día, Sonnet solo para resúmenes semanales y explicaciones complejas. Coste extra estimado: ~0,30€/mes.

## Implementación

- Modelo configurado en `backend/src/ai/bedrock.py` como constante `MODEL_ID`.
- Llamadas a Whisper en `backend/src/transcription.py` con `httpx`.
- Parámetro `/family-hub/openai/api-key` en SSM Parameter Store (SecureString) para Whisper.
- Sin abstracción / port — llamada directa al SDK. Cambiar de modelo es modificar una string.
