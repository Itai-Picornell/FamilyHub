# family-hub-scheduled-tasks

Lambda disparada por EventBridge Scheduler. Manda recordatorios y resúmenes a
un canal de Slack. No recibe webhooks.

## Jobs

| Job | Cuándo | Qué hace |
|---|---|---|
| `daily_reminder` | Cada día 07:00 (Europe/Madrid) | Eventos pendientes de HOY → canal. Silencio si no hay nada. |
| `weekly_summary` | Domingo 20:00 (Europe/Madrid) | Gastos últimos 7 días + eventos próximos 7 días → canal. |

Cada schedule de EventBridge invoca la Lambda con `{"job": "<nombre>"}` y el
handler hace dispatch.

## Configuración en AWS

| Campo | Valor |
|---|---|
| **Runtime** | Python 3.13 |
| **Architecture** | arm64 |
| **Handler** | `lambda_function.lambda_handler` |
| **Memory** | 256 MB |
| **Timeout** | 30 sec |
| **Execution role** | `family-hub-scheduled-tasks-role` |

### Variables de entorno

| Key | Value |
|---|---|
| `HOUSEHOLD_ID` | `default` |
| `LOG_LEVEL` | `INFO` |
| `SLACK_CHANNEL_ID` | ID del canal destino (ej. `C0123ABC...`) |

### EventBridge Scheduler (2 schedules)

| Nombre | ScheduleExpression | Timezone | Payload |
|---|---|---|---|
| `family-hub-daily-reminder` | `cron(0 7 * * ? *)` | `Europe/Madrid` | `{"job": "daily_reminder"}` |
| `family-hub-weekly-summary` | `cron(0 20 ? * SUN *)` | `Europe/Madrid` | `{"job": "weekly_summary"}` |

El timezone se ajusta solo al cambio verano/invierno.

## Desplegar

```bash
cd lambdas/family-hub-scheduled-tasks
zip lambda.zip lambda_function.py
```

Solo usa stdlib + boto3 (preinstalado). El zip es un único archivo.

## Tablas DynamoDB (solo lectura)

- `family-hub-expenses`
- `family-hub-events`
