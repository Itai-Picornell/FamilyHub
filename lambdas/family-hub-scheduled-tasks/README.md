# family-hub-scheduled-tasks

Lambda disparada por EventBridge Scheduler. **Stub — implementar en Fase 3.**

## Configuración en AWS (cuando llegue su momento)

| Campo | Valor |
|---|---|
| **Runtime** | Python 3.13 |
| **Architecture** | arm64 |
| **Handler** | `lambda_function.lambda_handler` |
| **Trigger** | EventBridge Scheduler con 3 schedules distintos |
| **Memory** | 512 MB |
| **Timeout** | 30 sec |

### Schedules de EventBridge

| Job | Cron | Hora local (España) |
|---|---|---|
| `weekly_summary` | `cron(0 19 ? * SUN *)` (UTC) | Dom 20:00 |
| `detect_anomalies` | `cron(0 8 * * ? *)` (UTC) | Diario 09:00 |
| `refresh_predictions` | `cron(0 5 1 * ? *)` (UTC) | Día 1 cada mes 06:00 |

Cada schedule invoca la Lambda con `{"job": "<nombre>"}`. El handler hace dispatch interno.

## Desplegar

```bash
cd lambdas/family-hub-scheduled-tasks
zip lambda.zip lambda_function.py
```

Subir el zip a la función desde la consola.
