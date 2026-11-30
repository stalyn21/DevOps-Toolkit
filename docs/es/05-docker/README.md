# Docker

Docker empaqueta una aplicación con todo lo que necesita y la ejecuta aislada del resto. La misma imagen va de tu máquina a producción.

1. [Conceptos](concepts.md): imágenes, capas, contenedores, redes y volúmenes
2. [Arquitectura](architecture.md): componentes, builds, redes y cuándo no usarlo
3. [Comandos](commands.md): referencia para el día a día
4. [Buenas prácticas](best-practices.md): Dockerfile, Compose y operación
5. [Casos de uso](use-cases.md): inspeccionar un deploy, imágenes pequeñas, respaldos
6. [Diagnóstico](troubleshooting.md): del error a la solución
7. [Seguridad](security.md): hardening, secretos y cadena de suministro
8. [Laboratorio](lab.md): nueve proyectos rotos para reparar

Archivos listos para copiar: [templates/docker](../../../templates/docker).

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿Qué imagen base? | Oficial, `slim`, con versión fija |
| ¿`CMD` o `ENTRYPOINT`? | `CMD` en forma exec. `ENTRYPOINT` si siempre ejecuta el mismo programa |
| ¿`COPY` o `ADD`? | `COPY` |
| ¿Dónde van los datos? | Volumen con nombre |
| ¿Un secreto en el build? | `RUN --mount=type=secret`, nunca `ARG` |
| ¿Publicar un puerto? | `127.0.0.1:8000:8000` salvo que deba ser público |
| ¿Montar el socket de Docker? | No: equivale a root en el host |
