# Plan de la PWA — Fase 5

> Decisiones cerradas antes de escribir código. Fuente de verdad del frontend.

## 1. Naturaleza

PWA **100% privada**. Toda la app vive tras login con Cognito. No hay landing
pública. El canal de entrada principal sigue siendo el bot de Slack; la web es
para **visualizar y consultar** (gráficos, calendario, dashboards).

## 2. Privacidad / anti-indexación (en lugar de SEO clásico)

El objetivo es que Google **NO** indexe nada (datos familiares privados):

- `robots.txt` → `Disallow: /` (todo bloqueado).
- `<meta name="robots" content="noindex, nofollow">` en `index.html`.
- Header `X-Robots-Tag: noindex` vía CloudFront Response Headers Policy.
- Sin sitemap, sin Open Graph de marketing.
- No hace falta SSG/prerender (no hay nada público que renderizar para crawlers).

## 3. Sistema de diseño

| Elemento | Decisión |
|---|---|
| **Paleta base** | Slate (`#0f172a` y escala slate) |
| **Acento** | Esmeralda (`#10b981`) |
| **Semánticos** | Verde = ingreso/ok, Rojo = gasto/alerta, Ámbar = aviso |
| **Tema** | Claro + oscuro con toggle. Por defecto sigue el sistema. Persistido en Pinia. |
| **Tipografía** | Inter (o system stack como fallback) |
| **Iconos** | lucide-vue-next |
| **Forma** | Cards redondeadas, sombras suaves, touch targets ≥ 44px |

## 4. Secciones (v1)

| Sección | Contenido |
|---|---|
| **Dashboard** | Gasto del mes, desglose por categoría (donut), próximos eventos, alertas |
| **Gastos** | Lista filtrable + gráfico de evolución + **predicción del próximo mes** |
| **Calendario** | Vista mensual/agenda de eventos |
| **Compra** | Lista de la compra, marcar comprado |
| **Notas** | Notas compartidas |

Chat web con el bot: v2 (opcional, fuera de v1).

## 5. UX mobile-first

- Bottom navigation bar (móvil) → sidebar/topbar en desktop.
- Una columna en móvil → grid en pantallas grandes.
- Skeleton loaders (TanStack Query).
- PWA instalable (manifest + service worker, vite-plugin-pwa).
- Gestos: pull-to-refresh, swipe para acciones.
- Nunca scroll horizontal.

## 6. Seguridad

| Capa | Medida |
|---|---|
| Auth | Cognito User Pool, JWT en cada request a pwa-api |
| Transporte | HTTPS forzado (CloudFront) |
| Headers | CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy vía CloudFront Response Headers Policy (Terraform) |
| API | pwa-api con Cognito JWT authorizer en API Gateway + CORS restringido a casa.itaipicornell.com |
| Bundle | Solo config pública (Cognito IDs, API URL). Cero secretos. |
| Indexación | noindex en todo (ver §2) |

## 7. Stack (ya definido en CLAUDE.md)

Vue 3 + TS + Vite + Pinia (estado UI: auth, tema) + TanStack Query (datos de
servidor) + Tailwind v4. Build → S3 → CloudFront (hosting ya montado en Fase 4).

## 8. Orden de implementación

1. Sistema de diseño base (Tailwind: tokens de color, fuentes; tema claro/oscuro)
2. Layout + bottom nav + router
3. Login con Cognito
4. pwa-api: Lambda + API Gateway + Cognito authorizer + endpoint `/dashboard`
5. Dashboard
6. Gastos (con predicción), Calendario, Compra, Notas
7. PWA: manifest, iconos, service worker
8. Seguridad: CSP headers en CloudFront + noindex
9. Pipeline de deploy del frontend (build → S3 → invalidación CloudFront)

## 9. Coste

~0€/mes añadido: Cognito (free tier 50k MAU permanente), Lambda y API Gateway
(free tier). Hosting ya creado en Fase 4.
