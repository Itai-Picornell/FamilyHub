# Decisión — Cuenta AWS compartida con otros proyectos personales

> Estado: **borrador**.

## Contexto

Family Hub se despliega en la misma cuenta AWS que Gienco y Portfolio-aws.

## Mitigaciones

- Naming prefix `family-hub-*` en todos los recursos
- Tag `Project=family-hub` obligatorio
- IAM least-privilege con ARNs específicos
- Budgets / alertas por tag
