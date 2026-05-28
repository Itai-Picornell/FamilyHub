# family-hub-slack-bot

Lambda que recibe los webhooks de Slack vía API Gateway HTTP API y conversa con
Claude (Bedrock) usando tool use, con memoria por conversación.

## Estructura del código

El código está dividido en módulos dentro de esta carpeta (todos van en el mismo zip):

| Archivo | Responsabilidad |
|---|---|
| `lambda_function.py` | Entry point: handler, bucle tool-use de Bedrock, dispatcher, system prompt |
| `shared.py` | Constantes, clientes AWS cacheados, secrets de SSM, helpers |
| `slack.py` | Verificación HMAC + envío de mensajes a Slack |
| `conversation.py` | Memoria conversacional (DynamoDB + TTL) |
| `expenses.py` | Dominio gastos: tools + acceso DynamoDB |
| `events.py` | Dominio eventos: tools + acceso DynamoDB |
| `shopping.py` | Dominio lista de la compra: tools + acceso DynamoDB |
| `notes.py` | Dominio notas: tools + acceso DynamoDB |

Cada dominio expone `TOOLS` (esquemas) y `execute()` (ejecución). Añadir un
dominio nuevo = un módulo nuevo + dos líneas en `lambda_function.py`
(`import` y añadirlo al dispatcher / `ALL_TOOLS`).

## Configuración en AWS

| Campo | Valor |
|---|---|
| **Runtime** | Python 3.13 |
| **Architecture** | arm64 |
| **Handler** | `lambda_function.lambda_handler` |
| **Memory** | 512 MB |
| **Timeout** | 30 sec |
| **Execution role** | `family-hub-slack-bot-role` |
| **Trigger** | API Gateway HTTP API (`POST /slack/events`) |

### Variables de entorno

| Key | Value |
|---|---|
| `HOUSEHOLD_ID` | `default` |
| `LOG_LEVEL` | `INFO` |

## Desplegar

Como ahora hay varios archivos, el despliegue es por zip (ya no copy-paste):

```bash
cd lambdas/family-hub-slack-bot
zip lambda.zip *.py
```

Consola Lambda → **Code** → **Upload from** → **.zip file** → `lambda.zip`.

Solo usa stdlib + boto3 (preinstalado en Lambda), así que el zip no lleva
dependencias externas.

## Visión (tickets con foto)

Si el usuario adjunta una foto de ticket en Slack, la Lambda la descarga
(`files:read`), la manda a Claude como bloque de imagen y Claude extrae el
gasto y lo registra con `register_expense`. Requiere el scope **`files:read`**
en la Slack App.

## Scopes de Slack necesarios

`chat:write`, `im:history`, `im:read`, `im:write`, `app_mentions:read`, `files:read`.

## Tablas DynamoDB que usa

- `family-hub-expenses` (gastos)
- `family-hub-events` (eventos, con TTL en `expires_at`)
- `family-hub-shopping` (lista de la compra, con TTL en `expires_at`)
- `family-hub-notes` (notas, sin TTL)
- `family-hub-conversations` (memoria, con TTL en `expires_at`)
