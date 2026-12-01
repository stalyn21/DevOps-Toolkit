# Conceptos de logs y trazas

## Las tres señales

| | Métrica | Log | Traza |
|---|---|---|---|
| Es | Un número en el tiempo | Un evento | El camino de una petición |
| Responde | ¿Va mal? ¿Cuánto? | ¿Por qué? | ¿Dónde? |
| El costo crece con | Las series | El volumen | Las peticiones y su profundidad |
| Detalle de cada petición | No | Sí | Sí |

## Un evento estructurado

```json
{"ts": "2026-03-01T10:00:00.123+00:00", "level": "error", "service": "shop", "message": "payment failed", "order_id": "A-17", "duration_ms": 812, "trace_id": "4e599a7cb08e0f7fe81a54ff701dacf2"}
```

El mensaje es constante y lo que varía va en campos. Así se puede contar, filtrar y agrupar sin expresiones regulares.

## Niveles

| Nivel | Significado |
|---|---|
| `error` | Una operación falló y alguien debería mirar |
| `warn` | Algo inesperado, pero la operación funcionó |
| `info` | Un evento relevante del negocio |
| `debug` | Detalle para desarrollar; apagado en producción |

Un error que se maneja y se repite en cada capa es un error: regístralo una sola vez, donde se decide qué hacer.

## Loki: streams

Loki solo indexa las **etiquetas**. Cada combinación de etiquetas es un stream, guardado en bloques comprimidos; el contenido se lee al preguntar.

| Dónde poner un campo | Para | Costo |
|---|---|---|
| Etiqueta | Pocos valores: servicio, entorno, nivel | Un stream por combinación |
| Metadatos estructurados | Muchos valores que se buscan: `trace_id` | Pequeño |
| La línea | Todo lo demás | Leerla al preguntar |

Una etiqueta con el usuario crea miles de streams diminutos: lento, caro y finalmente rechazado.

## Traza y span

```mermaid
flowchart TD
  A[gateway: POST /orders, 120 ms] --> B[orders: POST /orders, 100 ms]
B --> C[(base de datos: SELECT, 15 ms)]
  B --> D[payments: POST /charge, 70 ms]
```

Un **span** es una operación con inicio, fin, nombre, atributos, eventos y estado. Una **traza** es el árbol de spans que comparten `trace_id`; cada uno apunta a su padre.

| Tipo | Quién |
|---|---|
| `SERVER` | Atiende una petición |
| `CLIENT` | Hace una petición |
| `PRODUCER` / `CONSUMER` | Pone en una cola / saca de ella |
| `INTERNAL` | Un paso dentro del proceso |

## Estado

| Caso | Estado |
|---|---|
| 5xx en el servidor | Error |
| 4xx en el servidor | Sin definir: es un error de quien llama |
| 4xx o 5xx en el cliente | Error |
| Un intento falló y el siguiente funcionó | Sin definir, con un evento de excepción |

Una excepción que capturas **no** marca el span. Tienes que hacerlo tú.

## Contexto y propagación

El contexto es el span activo. Dentro de un proceso lo lleva la biblioteca; entre procesos viaja en una cabecera:

```text
traceparent: 00-4e599a7cb08e0f7fe81a54ff701dacf2-a64d91a2ce292c1c-01
version  trace_id                     span padre      muestreada
```

Quien llama debe **inyectar** y quien recibe debe **extraer**. Si falta cualquiera, la traza se corta en dos. También se pierde en colas, hilos y tareas programadas, si no se lleva a propósito.

**Baggage** son pares clave-valor que viajan con el contexto. Salen a todos los servicios, incluso ajenos: nada privado.

## Hijo o enlace

| Relación | Uso |
|---|---|
| Hijo | La operación es parte de la petición, aunque pase por una cola |
| Enlace | Un lote que procesa mensajes de muchas trazas, o un proceso muy posterior |

## Muestreo

| | Al inicio | Al final |
|---|---|---|
| Decide | Cuando la traza empieza | Cuando termina |
| Sabe si falló | No | Sí |
| Costo | Ninguno | Memoria, y que todos sus spans lleguen al mismo colector |

`ParentBased` hace que cada servicio respete la decisión del primero: si no, hay trazas incompletas.

**Calcula las métricas antes de muestrear.** Después, la cantidad de peticiones es la de la muestra.
