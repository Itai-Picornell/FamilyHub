# Idea futura — Visión / fotos en el bot

> Estado: **idea aparcada**. Decidir bien antes de implementar (Fase 6).

## Qué queremos

- Subir una **foto de un ticket** de compra → el bot extrae importe, tienda,
  fecha y registra el gasto solo.
- Subir una foto de un **presupuesto de la obra** → extraer conceptos e importes.
- "Cosas chulas" en general con imágenes.

## Servicios candidatos (el equivalente a Transcribe pero para imágenes)

| Servicio | Qué hace | Encaje |
|---|---|---|
| **Claude vision (Bedrock)** | Le mandas la imagen y Claude la "ve", entiende y extrae datos en un solo paso (incluso ejecuta tools). | **Favorito** — ya tenemos Bedrock; un solo servicio; el más inteligente |
| **Amazon Textract** | OCR estructurado de documentos/facturas (líneas, tablas, totales). Devuelve texto + estructura, luego hay que interpretarlo. | Muy bueno para facturas, pero requiere post-proceso e interpretar el texto aparte |
| **Amazon Rekognition** | Detección de objetos/caras/texto en imágenes generales. | Más para "qué hay en la foto", no para leer tickets |

## Flujo previsto (con Claude vision)

```
Usuario sube foto del ticket a Slack
   → Slack incluye la URL del archivo en el evento (scope files:read)
   → Lambda descarga la imagen de Slack (con el bot token)
   → la manda a Claude (Bedrock) como bloque de imagen + "extrae el gasto"
   → Claude llama a register_expense con los datos extraídos
   → confirmación en Slack
```

## Pendiente de decidir

- ¿Claude vision o Textract? (preliminar: Claude vision por simplicidad)
- Scope `files:read` en la Slack App + descargar el archivo autenticado.
- Coste por imagen en Bedrock (las imágenes consumen bastantes tokens de input).
- Tamaño/recorte de la imagen antes de mandarla (para no disparar tokens).
