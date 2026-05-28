# family-hub-pwa-api

Lambda que servirá la API REST de la PWA. **Stub — implementar en Fase 5.**

## Configuración en AWS (cuando llegue su momento)

| Campo | Valor |
|---|---|
| **Runtime** | Python 3.13 |
| **Architecture** | arm64 |
| **Handler** | `lambda_function.lambda_handler` |
| **Trigger** | API Gateway HTTP API con Cognito JWT authorizer |
| **Memory** | 512 MB |
| **Timeout** | 10 sec |

## Desplegar (mismo patrón que slack-bot)

```bash
cd lambdas/family-hub-pwa-api
zip lambda.zip lambda_function.py
```

Subir el zip a la función desde la consola.
