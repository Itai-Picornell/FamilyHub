# Configuración manual de infraestructura AWS

> Documento vivo — actualizar cada vez que se cree un recurso nuevo en consola.
> Región: `eu-south-2`. Tag obligatorio: `Project=family-hub`.

## Cognito User Pool — `family-hub-cognito-pool`

## DynamoDB

### `family-hub-expenses`
### `family-hub-events`
### `family-hub-shopping`
### `family-hub-recipes`
### `family-hub-notes`
### `family-hub-companies`
### `family-hub-users`

## S3

### `family-hub-uploads`

## Secrets Manager

- `family-hub-slack-bot-token`
- `family-hub-slack-signing-secret`
- `family-hub-openai-api-key`

## IAM roles

- `family-hub-lambda-slack-role`
- `family-hub-lambda-pwa-role`
- `family-hub-lambda-scheduled-role`
- `family-hub-github-oidc-role`

## Lambdas

- `family-hub-slack-bot`
- `family-hub-pwa-api`
- `family-hub-scheduled-tasks`

## API Gateway HTTP API

## EventBridge Scheduler

## Route 53

- Subdominio: `casa.itaipicornell.com`
