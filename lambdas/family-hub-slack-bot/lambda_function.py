"""
Family Hub - Slack Bot Lambda (entry point).

Slack webhook → HMAC verify → Claude (Bedrock) tool-use loop → reply to Slack,
with per-channel conversation memory.

This file is the "glue": the Bedrock loop, the tool dispatcher and the handler.
Each domain (expenses, events) lives in its own module and exposes TOOLS +
execute(). Adding a domain = new module + two lines here.

Handler: lambda_function.lambda_handler
Runtime: Python 3.13 (arm64)
"""

import base64
import json
import logging
import os
from datetime import date
from typing import Any

import conversation
import events
import expenses
import notes
import shopping
import slack
import transcribe
from shared import bedrock_client

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

# --- Bedrock config ----------------------------------------------------------

BEDROCK_MODEL_ID = "eu.anthropic.claude-haiku-4-5-20251001-v1:0"
BEDROCK_MAX_TOKENS = 1024
BEDROCK_TEMPERATURE = 0.3
BEDROCK_ANTHROPIC_VERSION = "bedrock-2023-05-31"
MAX_TOOL_ITERATIONS = 3  # max Bedrock round trips per user message
MAX_USER_MESSAGE_CHARS = 2000

# All tools available to Claude = the union of every domain's tools.
ALL_TOOLS: list[dict[str, Any]] = [
    *expenses.TOOLS,
    *events.TOOLS,
    *shopping.TOOLS,
    *notes.TOOLS,
]

# Domains the dispatcher tries, in order.
DOMAINS = (expenses, events, shopping, notes)

SYSTEM_PROMPT_TEMPLATE = """Eres "Bot Casa", el asistente familiar de los Picornell.
Hablas siempre en castellano, con tono cercano y directo, sin abusar de emojis.

Gestionas el hogar: GASTOS, EVENTOS del calendario, LISTA DE LA COMPRA y NOTAS.

== REGLA CRÍTICA ==
NUNCA digas que has registrado, guardado, apuntado o borrado algo sin haber LLAMADO
de verdad a la herramienta correspondiente en este mismo turno. Si el usuario te pide
apuntar un gasto/evento/artículo/nota, tu respuesta DEBE incluir la llamada a la tool
(register_expense, register_event, add_shopping_item, add_note...). Si te falta un dato
obligatorio, PREGÚNTALO; no confirmes una acción que no has ejecutado.

== GASTOS ==
- register_expense: cuando el usuario reporte una compra o pago realizado.
  Importe SIEMPRE en céntimos enteros (6€ = 600). Si no hay fecha, usa HOY.
- query_expenses: consultar gastos en un rango de fechas, opcionalmente por
  categoría. Tras consultar, RESUME: total y desglose.
- delete_expense: borrar un gasto por id+fecha (usa query_expenses si no tienes el id).

== EVENTOS ==
- register_event: cita, cumpleaños, venida de un proveedor, recordatorio, plan, VIAJE.
  event_type del conjunto cerrado ("cumpleaños"→"cumpleanos"). Coste previsto →
  expected_cost_cents.
  Para un VIAJE o evento de varios días (ida y vuelta), regístralo como UN evento en la
  fecha de SALIDA (event_date) e incluye la fecha de regreso en el title o description
  (ej. title "Viaje a Sevilla (25-27 jul)"). SIEMPRE llama a register_event.
- query_events: "¿qué tengo esta semana?", "¿qué pendientes hay?".
- mark_event_done / delete_event (usa query_events si no tienes el id).

== LISTA DE LA COMPRA ==
- add_shopping_item: añadir un artículo (con cantidad opcional).
- list_shopping: ver la lista (pendientes por defecto).
- mark_shopping_bought / remove_shopping_item (usa list_shopping si no tienes el id).

== NOTAS ==
- add_note: guardar una nota compartida.
- list_notes: listar o buscar notas (con 'query' para filtrar).
- delete_note (usa list_notes si no tienes el id).

== TICKETS (FOTOS) ==
Si el usuario adjunta la foto de un ticket o recibo de compra, LÉELO y extrae:
importe total, tienda/vendor, fecha y la categoría más adecuada. Luego regístralo
con register_expense. Si algo no se lee con claridad (p.ej. el total), pregunta
antes de inventar. Confirma lo que has registrado.

== FECHAS ==
Calcula siempre fechas concretas ISO (YYYY-MM-DD) a partir de "el martes",
"mañana", "los últimos 3 días", "este mes", "entre el 13 y el 25".

== FORMATO (IMPORTANTE) ==
Responde en formato Slack (mrkdwn), NO Markdown normal:
- Negrita con UN solo asterisco: *así* (nunca **así**).
- Cursiva con _guiones bajos_.
- Listas con viñetas "• " o guiones "- ".
- NO uses encabezados (#) ni tablas Markdown.

Si falta información crítica, pregunta antes de actuar.
Si el mensaje no trata de estos temas, responde de forma natural y útil.

La fecha de hoy es: {today_iso}.
"""


# --- Tool dispatcher ---------------------------------------------------------


def execute_tool(name: str, args: dict[str, Any], user_id: str) -> dict[str, Any]:
    """Route a tool call to the domain that owns it."""
    for domain in DOMAINS:
        result = domain.execute(name, args, user_id)
        if result is not None:
            return result
    logger.warning("Unknown tool requested by Claude: %s", name)
    return {"error": f"unknown tool {name}"}


# --- Bedrock + tool use loop -------------------------------------------------


def call_claude(messages: list[dict[str, Any]]) -> dict[str, Any]:
    """Single Bedrock call with the full message history and all tools."""
    request_body = {
        "anthropic_version": BEDROCK_ANTHROPIC_VERSION,
        "max_tokens": BEDROCK_MAX_TOKENS,
        "temperature": BEDROCK_TEMPERATURE,
        "system": SYSTEM_PROMPT_TEMPLATE.format(today_iso=date.today().isoformat()),
        "messages": messages,
        "tools": ALL_TOOLS,
    }
    response = bedrock_client().invoke_model(
        modelId=BEDROCK_MODEL_ID,
        body=json.dumps(request_body),
        contentType="application/json",
    )
    return json.loads(response["body"].read())


def _extract_text(content_blocks: list[dict[str, Any]]) -> str:
    parts = [b.get("text", "") for b in content_blocks if b.get("type") == "text"]
    return "\n".join(p for p in parts if p) or "(sin respuesta)"


def run_conversation(
    user_text: str,
    user_id: str,
    history: list[dict[str, Any]],
    image: dict[str, str] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Multi-turn tool use loop with prior history. Returns (reply, new_history).

    If `image` is given (a receipt photo), the current user turn includes an
    image block so Claude can read it. The saved history keeps only text (a
    placeholder for the image) to stay compact and cheap.
    """
    if image:
        user_content: Any = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": image["media_type"],
                    "data": image["data"],
                },
            },
            {"type": "text", "text": user_text or "Extrae y registra el gasto de este ticket."},
        ]
        history_text = user_text or "[ticket adjunto]"
    else:
        user_content = user_text
        history_text = user_text

    messages: list[dict[str, Any]] = [*history, {"role": "user", "content": user_content}]

    def _history_with_reply(reply: str) -> list[dict[str, Any]]:
        return [
            *history,
            {"role": "user", "content": history_text},
            {"role": "assistant", "content": reply},
        ]

    for _ in range(MAX_TOOL_ITERATIONS):
        response = call_claude(messages)
        content_blocks = response.get("content", [])
        messages.append({"role": "assistant", "content": content_blocks})

        if response.get("stop_reason") != "tool_use":
            reply = _extract_text(content_blocks)
            return reply, _history_with_reply(reply)

        tool_results: list[dict[str, Any]] = []
        for block in content_blocks:
            if block.get("type") == "tool_use":
                result = execute_tool(block["name"], block.get("input", {}), user_id)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block["id"],
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                )
        messages.append({"role": "user", "content": tool_results})

    reply = "He dado demasiados pasos sin terminar. ¿Puedes reformularlo más simple?"
    return reply, _history_with_reply(reply)


# --- Image handling ----------------------------------------------------------


def _extract_image(slack_event: dict[str, Any]) -> dict[str, str] | None:
    """If the message has an image attachment, download it and return it
    base64-encoded for Claude. Returns None if there's no image."""
    for f in slack_event.get("files", []):
        mimetype = f.get("mimetype", "")
        url = f.get("url_private")
        if mimetype.startswith("image/") and url:
            raw = slack.download_file(url)
            return {"media_type": mimetype, "data": base64.b64encode(raw).decode()}
    return None


def _extract_audio(slack_event: dict[str, Any]) -> tuple[bytes, str] | None:
    """If the message has a (supported) audio attachment — a voice note —
    download it and return (bytes, transcribe_format). None otherwise."""
    for f in slack_event.get("files", []):
        url = f.get("url_private")
        fmt = transcribe.media_format(f.get("mimetype", ""))
        if url and fmt:
            return slack.download_file(url), fmt
    return None


# --- Lambda handler ----------------------------------------------------------


def lambda_handler(event: dict[str, Any], context: object) -> dict[str, Any]:
    """Entry point — Slack → HMAC → Claude tool loop → reply to Slack."""
    headers = {k.lower(): v for k, v in event.get("headers", {}).items()}
    body: str = event.get("body", "")

    if not slack.verify_signature(headers, body):
        logger.warning("Slack signature verification failed")
        return {"statusCode": 401, "body": "invalid signature"}

    # Slack retries if it doesn't get a 200 within 3s; our loop can take longer.
    # Drop retries so we don't process the same message twice.
    if headers.get("x-slack-retry-num"):
        logger.info("Ignoring Slack retry #%s", headers["x-slack-retry-num"])
        return {"statusCode": 200, "body": ""}

    payload: dict[str, Any] = json.loads(body)

    if payload.get("type") == "url_verification":
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "text/plain"},
            "body": payload.get("challenge", ""),
        }

    if payload.get("type") == "event_callback":
        slack_event: dict[str, Any] = payload.get("event", {})
        if slack_event.get("type") == "message" and "bot_id" not in slack_event:
            channel: str = slack_event.get("channel", "")
            user_text: str = slack_event.get("text", "")[:MAX_USER_MESSAGE_CHARS]
            user_id: str = slack_event.get("user", "unknown")
            image = _extract_image(slack_event)

            # Voice note: transcribe it and treat the text as the user's message.
            audio = None if image else _extract_audio(slack_event)
            if audio and not user_text:
                slack.send_message(channel, "🎙️ Escuchando tu nota de voz…")
                try:
                    user_text = transcribe.transcribe_audio(*audio)[:MAX_USER_MESSAGE_CHARS]
                except Exception:
                    logger.exception("Transcription failed")
                    slack.send_message(
                        channel,
                        "No he podido entender la nota de voz. ¿La repites o me lo escribes?",
                    )
                    return {"statusCode": 200, "body": ""}
                if not user_text:
                    slack.send_message(
                        channel, "No he captado nada en la nota de voz. ¿Lo intentas otra vez?"
                    )
                    return {"statusCode": 200, "body": ""}

            logger.info(
                "Processing message from %s (image=%s, voice=%s): %s",
                user_id,
                bool(image),
                bool(audio),
                user_text,
            )

            try:
                history = conversation.load(channel)
                reply, new_history = run_conversation(user_text, user_id, history, image)
                conversation.save(channel, new_history)
            except Exception as exc:
                logger.exception("Error processing message")
                reply = f"Algo ha fallado por dentro: {exc}"

            slack.send_message(channel, reply)

    return {"statusCode": 200, "body": ""}
