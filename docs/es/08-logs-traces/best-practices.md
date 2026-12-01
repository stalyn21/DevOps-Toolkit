# Buenas prácticas de logs y trazas

Las plantillas de [`templates/logs`](../../../templates/logs/config.alloy) y [`templates/traces`](../../../templates/traces/collector.yml) aplican lo siguiente, y son las que ejecuta el laboratorio.

## Escribir logs

- JSON, una línea por evento, a `stdout`. La aplicación no rota ni envía archivos.
- Mensaje constante y campos variables: `payment failed` con `order_id`, no `payment of A-17 failed`.
- UTC, ISO 8601, con milisegundos. Unidades en el nombre: `duration_ms`.
- Los mismos nombres en todos los servicios. Usa las [convenciones semánticas](https://opentelemetry.io/docs/specs/semconv/).
- `trace_id` y `span_id` en cada evento de una petición.
- Un evento al final de cada petición, con todo lo que sabes: ruta, estado, duración, tipo de usuario.
- La excepción en su campo, con el stack trace, en el mismo evento.

## No escribir

- Contraseñas, tokens, cookies, tarjetas, documentos, cuerpos completos.
- El mismo error en cada capa.
- Una línea por iteración de un bucle.
- Comprobaciones de salud exitosas.
- Lo que es una métrica: "1523 filas procesadas" cada segundo.

## Loki

- Etiquetas: servicio, entorno, nivel y poco más. Menos de diez, con pocos valores.
- `trace_id` en metadatos estructurados.
- Límites: streams, tamaño de línea, velocidad. Un error de un servicio no debe derribar al resto.
- Retención con el compactor, y distinta por servicio con `retention_stream`.
- La etiqueta del nombre de archivo cambia en cada rotación: quítala.

## Pipelines

1. Unir las líneas de un evento (`multiline`).
2. Ocultar secretos, **antes** de que algo guarde o copie.
3. Descartar ruido.
4. Analizar, y tomar la hora del evento.
5. Etiquetas y metadatos.

Prueba el pipeline con ejemplos reales, incluidos los que **no** deben cambiar.

## Spans

- Nombre: verbo y plantilla. `GET /orders/{id}`, `SELECT orders`, `orders process`.
- Un span por llamada remota y por paso significativo; no uno por función.
- Atributos que ayuden a filtrar: ruta, estado, tamaño, versión, flags.
- Registra la excepción **y** marca el estado.
- Los atributos conocidos al inicio van al crear el span: el muestreador solo ve esos.
- Primero instrumentación automática; a mano, lo que es de tu negocio.

## Recurso

`service.name`, `service.version` y `deployment.environment.name` en todo. Sin `service.name`, todo se llama `unknown_service`.

## El final del proceso

Los spans se envían en lotes. Un proceso que termina de golpe pierde los últimos, justo los de la falla: maneja `SIGTERM` y llama a `shutdown()`.

## La observabilidad no debe tumbar el servicio

- Envío en segundo plano, con una cola limitada que descarta al llenarse.
- Tiempos de espera cortos hacia el colector.
- El servicio debe funcionar con el colector caído: pruébalo.

## Costos

| Palanca | Efecto |
|---|---|
| Descartar comprobaciones de salud y `debug` | Suele ser el mayor ahorro en logs |
| Retención por importancia | Semanas de `error`, días de `info` |
| Muestreo al final | Conserva lo importante con 5 a 10% del volumen |
| Métricas a partir de logs | Contar sin guardar cada línea |
