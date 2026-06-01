# Configuración manual de infraestructura AWS

> Documento vivo — actualizar cada vez que se cree un recurso nuevo en consola.
> Región: `eu-south-2`. Tag obligatorio: `Project=family-hub`.

## Recursos preexistentes (no creados por este proyecto)

### Route 53 — zona `itaipicornell.com`
Zona ya existente. Family Hub solo añade el registro `casa.itaipicornell.com`.

### ACM — certificado (us-east-1)
- Ya existe en `us-east-1` (obligatorio para CloudFront).
- **Dominio principal:** `itaipicornell.com`. SAN: `*.itaipicornell.com`.
- ARN: `arn:aws:acm:us-east-1:<ACCOUNT_ID>:certificate/a3c0e32c-...`
- Terraform lo localiza solo (data source por dominio principal). No se crea.

## Hosting estático (Terraform) — Fase 4 ✓

Gestionado por `infra/terraform/static-site/`. Recursos creados con `terraform apply`:

| Recurso | Valor |
|---|---|
| S3 bucket (privado) | `family-hub-bucket-frontend` |
| CloudFront distribution | `E22O5CTK85F7JP` (`dq50wnks7ltgs.cloudfront.net`) |
| Origin Access Control | `E1W825G9J311KU` |
| Route 53 record | `casa.itaipicornell.com` → CloudFront (A alias) |
| Bucket policy | solo CloudFront (vía OAC) puede leer |

URL: `https://casa.itaipicornell.com`. El estado de Terraform es **local**
(`terraform.tfstate`, gitignored).

### Usuario IAM operador
- `family-hub` con policy `family-hub-operator-policy` (DynamoDB + SSM + KMS +
  Bedrock + S3/CloudFront/Route53/ACM para Terraform). Sustituyó a `family-hub-dev`.

## Cognito User Pool — `family-hub-cognito-pool` (✓ creado)

- **User Pool ID:** `eu-south-2_DF1B9hJXL`
- **App client (`family-hub-pwa`) ID:** `2l8u1ndml1ggfikq93g4d43hqc` (public, sin secret)
- **ARN:** `arn:aws:cognito-idp:eu-south-2:<ACCOUNT_ID>:userpool/eu-south-2_DF1B9hJXL`
- **Sign-in:** email · **Self-registration:** deshabilitado (usuarios creados por admin)
- **MFA:** off · **Auth flow:** SRP + refresh token
- El Pool ID y el Client ID son **públicos** (se incrustan en el bundle de la PWA).
  El ARN se usará en el JWT authorizer de API Gateway para `pwa-api`.

## DynamoDB

### `family-hub-expenses`

**Status:** ✓ creada (2026-05-26)
**ARN:** `arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-expenses`
**Region:** `eu-south-2`
**Billing mode:** On-demand (PAY_PER_REQUEST) — sin reserva, paga por uso.
**Encryption:** Owned by Amazon DynamoDB (sin coste extra).
**Tags:** `Project=family-hub`

> El `<ACCOUNT_ID>` real se inyecta en runtime desde la variable de entorno `AWS_ACCOUNT_ID`
> (o se lee con `boto3.client("sts").get_caller_identity()`). Mantener el ID fuera del repo
> es buena práctica si el repo va a ser público en algún momento.

**Atributos del item (Pydantic `Expense`):**

| Campo | Tipo DynamoDB | Obligatorio | Notas |
|---|---|---|---|
| `id` | String | sí | ULID, ordenable por tiempo. |
| `amount_cents` | Number | sí | Importe **en céntimos** (650 = 6,50€). Nunca float. |
| `currency` | String | no | Default `"EUR"`. |
| `category` | String | sí | Set cerrado: `comida \| obra \| luz \| agua \| gas \| telefono_internet \| transporte \| ocio \| hogar \| salud \| otros`. |
| `vendor` | String | sí | Texto libre. |
| `description` | String | no | Detalle largo opcional. |
| `expense_date` | String | sí | ISO `YYYY-MM-DD` — la fecha real del gasto. |
| `created_at` | String | sí | ISO datetime UTC — cuándo se registró en el sistema. |
| `created_by` | String | sí | `slack_user_id` o `cognito_sub`. |
| `event_id` | String | no | FK a `family-hub-events` si el gasto está asociado a un evento. |
| `company_id` | String | no | FK a `family-hub-companies` si vincula con un proveedor registrado. |

**Esquema de claves:**

```
PK     = "HOUSEHOLD#default"                          # partition key
SK     = "EXPENSE#<expense_date>#<ulid>"              # sort key
GSI1PK = "CATEGORY#<category>"                        # GSI hash key
GSI1SK = "<expense_date>#<ulid>"                      # GSI range key
```

**Índices a crear en consola:**

| Nombre | PK | SK | Proyección | Para qué |
|---|---|---|---|---|
| Tabla principal | `PK` (String) | `SK` (String) | — | Listar gastos por fecha / rango |
| `GSI1` | `GSI1PK` (String) | `GSI1SK` (String) | `ALL` | Listar gastos por categoría |

**Ejemplos de items reales:**

```json
{
  "PK": "HOUSEHOLD#default",
  "SK": "EXPENSE#2026-05-15#01HXYZABC123DEF456",
  "GSI1PK": "CATEGORY#comida",
  "GSI1SK": "2026-05-15#01HXYZABC123DEF456",
  "id": "01HXYZABC123DEF456",
  "amount_cents": 600,
  "currency": "EUR",
  "category": "comida",
  "vendor": "Mercadona",
  "description": "pan y leche",
  "expense_date": "2026-05-15",
  "created_at": "2026-05-15T18:42:00Z",
  "created_by": "U12345SLACK"
}
```

**Patrones de consulta soportados:**

| Caso de uso | Query | Coste |
|---|---|---|
| Gastos de mayo 2026 | `PK = HOUSEHOLD#default AND begins_with(SK, "EXPENSE#2026-05")` | 1 query, barata |
| Gastos de obra este año | `GSI1PK = CATEGORY#obra AND begins_with(GSI1SK, "2026")` | 1 query a GSI1 |
| Gastos de luz últimos 6 meses (anomalías) | `GSI1PK = CATEGORY#luz AND GSI1SK BETWEEN "2025-11" AND "2026-05~"` | 1 query a GSI1 |
| Los últimos 10 gastos | `PK = HOUSEHOLD#default AND begins_with(SK, "EXPENSE#")` + `Limit=10, ScanIndexForward=false` | 1 query |
| "¿le pagué a Pedro?" (sin GSI por company) | leer gastos del último mes + filtrar en memoria por `company_id` o `vendor` | aceptable mientras volumen bajo |

**TTL:** **NO** se aplica en esta tabla — los gastos son histórico permanente.

### `family-hub-events`

**Region:** `eu-south-2` · **Billing:** On-demand · **Tags:** `Project=family-hub`
**TTL:** activado en `expires_at` (Unix). Los eventos se autoborran **90 días después** de su fecha.
**Sin GSI** — consultas por rango de fecha vía tabla principal; estado/tipo se filtran en memoria.

**Atributos del item:**

| Campo | Tipo DynamoDB | Obligatorio | Notas |
|---|---|---|---|
| `id` | String | sí | uuid corto |
| `title` | String | sí | "Viene Pedro a la pared" |
| `event_date` | String | sí | ISO `YYYY-MM-DD` |
| `event_time` | String | no | `HH:MM` |
| `event_type` | String | sí | `obra \| cita \| cumpleanos \| recordatorio \| personal \| otros` |
| `description` | String | no | Detalle |
| `location` | String | no | Dónde |
| `expected_cost_cents` | Number | no | Coste previsto en céntimos |
| `status` | String | sí | `pending \| done \| cancelled` |
| `created_at` | String | sí | ISO datetime UTC |
| `created_by` | String | sí | slack_user_id |
| `expires_at` | Number | sí | TTL: medianoche(event_date) + 90 días |

**Esquema de claves:**

```
PK = "HOUSEHOLD#default"
SK = "EVENT#<event_date>#<id>"
```

**Patrones de consulta:**

| Caso de uso | Query |
|---|---|
| Eventos de esta semana | `PK = HOUSEHOLD#default AND SK BETWEEN "EVENT#2026-06-01" AND "EVENT#2026-06-07~"` |
| Próximos eventos | `PK = HOUSEHOLD#default AND SK >= "EVENT#<hoy>"` |
| Pendientes / por tipo | query por fecha + filtrar `status`/`event_type` en memoria |

### `family-hub-shopping`

**Region:** `eu-south-2` · **Billing:** On-demand · **Tags:** `Project=family-hub`
**TTL:** activado en `expires_at` — los artículos se autoborran 30 días tras crearse.
**Sin GSI.** Claves: `PK = HOUSEHOLD#default`, `SK = SHOP#<id>`.

| Campo | Tipo | Notas |
|---|---|---|
| `id`, `item` | String | artículo |
| `quantity` | String | opcional ("2 litros") |
| `status` | String | `pending` / `bought` |
| `created_at`, `created_by` | String | — |
| `expires_at` | Number | TTL (now + 30 días) |

### `family-hub-recipes`

> Pendiente — mismo patrón cuando se implemente.

### `family-hub-notes`

**Region:** `eu-south-2` · **Billing:** On-demand · **Tags:** `Project=family-hub`
**Sin TTL** (notas permanentes). **Sin GSI.** Claves: `PK = HOUSEHOLD#default`, `SK = NOTE#<id>`.

| Campo | Tipo | Notas |
|---|---|---|
| `id`, `content` | String | texto de la nota |
| `title` | String | opcional |
| `created_at`, `created_by` | String | — |
### `family-hub-companies`
### `family-hub-users`

## S3

### `family-hub-audio`
Bucket privado para el audio de las notas de voz (entrada de Amazon Transcribe).
- **Región `eu-west-1` (Irlanda), NO `eu-south-2`.** Amazon Transcribe no está disponible
  en `eu-south-2` (España), y exige que el bucket de entrada esté en la **misma región**
  que el job. Por eso esta sub-función (Transcribe + su bucket) vive en `eu-west-1`; el
  resto del proyecto sigue en `eu-south-2`.
- Sin acceso público, cifrado en reposo (SSE-S3 por defecto).
- **Regla de ciclo de vida**: borrar objetos con prefijo `audio/` a **1 día** (el código
  ya los borra tras transcribir; la regla es la red de seguridad).
- Lo usa `family-hub-slack-bot` (sube el audio, lanza el job, borra el objeto), con
  clientes boto3 apuntando a `eu-west-1` (constante `TRANSCRIBE_REGION`).

## SSM Parameter Store

> Usamos SSM en lugar de Secrets Manager por coste (gratis vs $0.40/secreto/mes).
> Mismo cifrado en reposo via `SecureString` con la AWS-managed KMS key `alias/aws/ssm`.
> Naming en rutas para facilitar permisos IAM por prefijo: `/family-hub/*`.

| Nombre | Tipo | Para qué |
|---|---|---|
| `/family-hub/slack/bot-token` | SecureString | Bot User OAuth Token (xoxb-) |
| `/family-hub/slack/signing-secret` | SecureString | HMAC para verificar webhooks de Slack |

> La transcripción de voz usa **Amazon Transcribe** (nativo AWS), así que **no hay
> clave de OpenAI** que guardar. Un secret externo menos.

## IAM

### Usuarios

#### `family-hub-dev` (✓ creado)
Usuario para desarrollo local desde tu Mac. Sin acceso a la consola, solo Access Key.
Policy adjunta: `family-hub-dev-policy` (DynamoDB + SSM + KMS + Bedrock + STS).

### Roles

#### `family-hub-slack-bot-role` (✓ creado)
**ARN:** `arn:aws:iam::<ACCOUNT_ID>:role/family-hub-slack-bot-role`
**Trust:** `lambda.amazonaws.com` (solo el servicio Lambda puede asumirlo).
**Policy adjunta:** `family-hub-slack-bot-policy`.

**Permisos extra para notas de voz (pendiente de añadir):**
- `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject` sobre `arn:aws:s3:::family-hub-audio/*`
- `transcribe:StartTranscriptionJob`, `transcribe:GetTranscriptionJob`, `transcribe:DeleteTranscriptionJob` (Resource `*` — Transcribe no soporta ARNs por recurso en estas acciones)
- **Timeout del Lambda 180s** (Transcribe batch puede tardar 60-150s; el código espera hasta 150s).

#### `family-hub-scheduled-tasks-role` (✓ creado)
Trust: `lambda.amazonaws.com`. Policy: `family-hub-scheduled-tasks-policy`
(Logs + SSM GetParameter + KMS Decrypt + DynamoDB Query/GetItem solo lectura).

#### `family-hub-github-oidc-role` (✓ creado)
**ARN:** `arn:aws:iam::<ACCOUNT_ID>:role/family-hub-github-oidc-role`
**Trust:** Web identity `token.actions.githubusercontent.com`, condicionado a
`repo:Itai-Picornell/FamilyHub:ref:refs/heads/main`.
**Policy:** `family-hub-github-deploy-policy`:
- `lambda:UpdateFunctionCode` + `lambda:GetFunction` sobre `family-hub-*` (deploy de las 3 Lambdas, incluida `pwa-api`).
- `s3:ListBucket` sobre `family-hub-bucket-frontend` y `s3:PutObject|DeleteObject` sobre `.../*` (sync del build).
- `cloudfront:CreateInvalidation` sobre la distribución `E22O5CTK85F7JP` (invalidar caché tras desplegar).

Usado por `.github/workflows/deploy-lambdas.yml` (Lambdas) y `frontend-ci.yml` (build + S3 + invalidación).

#### `family-hub-pwa-api-role` (✓ creado)
Rol de la Lambda `family-hub-pwa-api`. `dynamodb:Query` sobre las 4 tablas de dominio,
`dynamodb:PutItem` sobre events/shopping/notes, y logs de la función.

### OIDC Identity Provider (✓ creado)
`token.actions.githubusercontent.com`, audience `sts.amazonaws.com`. Para GitHub Actions.

### Policies

#### `family-hub-dev-policy` (✓ creada)
Permisos del usuario de desarrollo local. Algo más amplia que las de Lambda (incluye Scan, DescribeTable) para iterar cómodo.

#### `family-hub-slack-bot-policy` (✓ creada)
Permisos mínimos de la Lambda slack-bot:
- `logs:*` solo sobre `/aws/lambda/family-hub-slack-bot`
- `ssm:GetParameter[s]` sobre `/family-hub/*`
- `kms:Decrypt` condicionado a `kms:ViaService = ssm.eu-south-2.amazonaws.com`
- `dynamodb:*` (CRUD + Query) sobre `family-hub-*`
- `bedrock:InvokeModel` sobre Haiku/Sonnet

## Lambdas

- `family-hub-slack-bot`
- `family-hub-pwa-api`
- `family-hub-scheduled-tasks`

## IAM role — `family-hub-pwa-api-role` (✓ creado)

Rol dedicado de la Lambda `family-hub-pwa-api` (un rol por Lambda, sin compartir).
Least-privilege para el CRUD de la PWA:
- **Query** en las 4 tablas (lectura).
- **PutItem** en events/shopping/notes (altas rápidas).
- **DeleteItem** en las 4 (borrar desde la web).
- **UpdateItem** en shopping (marcar comprado/pendiente).
- Los gastos: lectura + borrado; se *crean* solo por Slack/visión.

- Trust: `lambda.amazonaws.com`

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadDomainTables",
      "Effect": "Allow",
      "Action": "dynamodb:Query",
      "Resource": [
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-expenses",
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-events",
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-shopping",
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-notes"
      ]
    },
    {
      "Sid": "WriteQuickAddTables",
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": [
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-events",
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-shopping",
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-notes"
      ]
    },
    {
      "Sid": "DeleteDomainItems",
      "Effect": "Allow",
      "Action": "dynamodb:DeleteItem",
      "Resource": [
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-expenses",
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-events",
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-shopping",
        "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-notes"
      ]
    },
    {
      "Sid": "UpdateShoppingStatus",
      "Effect": "Allow",
      "Action": "dynamodb:UpdateItem",
      "Resource": "arn:aws:dynamodb:eu-south-2:<ACCOUNT_ID>:table/family-hub-shopping"
    },
    {
      "Sid": "Logs",
      "Effect": "Allow",
      "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:eu-south-2:<ACCOUNT_ID>:log-group:/aws/lambda/family-hub-pwa-api:*"
    }
  ]
}
```

## API Gateway HTTP API — `family-hub-pwa-api` (pendiente de crear)

HTTP API **independiente** de la del slack-bot (auth distinta: aquí JWT de Cognito;
en Slack, HMAC dentro del Lambda). La consume la PWA.

- Integración: Lambda proxy (payload v2.0) → `family-hub-pwa-api`
- Rutas: `GET /{proxy+}` y `POST /{proxy+}` (el Lambda enruta internamente). **No usar `ANY`**:
  cubriría `OPTIONS` y el preflight de CORS pasaría por el authorizer (401). Sin ruta
  `OPTIONS`, API Gateway auto-responde el preflight (204).
- **Authorizer JWT (Cognito):**
  - Identity source: `$request.header.Authorization`
  - Issuer: `https://cognito-idp.eu-south-2.amazonaws.com/eu-south-2_DF1B9hJXL`
  - Audience: `2l8u1ndml1ggfikq93g4d43hqc` (app client de la PWA)
  - Adjuntado a las rutas `GET /{proxy+}` y `POST /{proxy+}`
- Stage: `$default` con auto-deploy
- **CORS** (la PWA llama directa a la API → cross-origin):
  - Allow origins: `https://casa.itaipicornell.com`, `http://localhost:5173` (dev)
  - Allow methods: `GET`, `POST`, `OPTIONS`
  - Allow headers: `authorization`, `content-type`
  - Max age: 600
  - (HTTP API responde el preflight `OPTIONS` automáticamente, sin pasar por el authorizer ni la Lambda.)
- Invoke URL (rellenar tras crear): `https://________.execute-api.eu-south-2.amazonaws.com`
  → va al frontend en `VITE_API_BASE_URL`.

> **Patrón elegido: la PWA llama a API Gateway directamente** (no a través de CloudFront).
> Tras el login en Cognito, el navegador manda el JWT en `Authorization: Bearer` al
> authorizer de la API. CloudFront sigue sirviendo SOLO los ficheros estáticos de la web.
> (Alternativa descartada: enrutar `/api/*` por CloudFront para evitar CORS y ocultar la
> URL; más piezas en Terraform para una ventaja pequeña en una app familiar.)

## EventBridge Scheduler

## Route 53

- Subdominio: `casa.itaipicornell.com`
