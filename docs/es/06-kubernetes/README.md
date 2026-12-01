# Kubernetes y Helm

Kubernetes mantiene el estado que declaras: cuántas copias, con qué recursos y quién puede llegar a ellas. Helm empaqueta esas declaraciones y versiona sus instalaciones.

1. [Conceptos](concepts.md): objetos, reconciliación, recursos y probes
2. [Arquitectura](architecture.md): componentes, red, almacenamiento y estrategias de despliegue
3. [Comandos](commands.md): referencia de kubectl y Helm
4. [Buenas prácticas](best-practices.md): cargas, charts y operación
5. [Casos de uso](use-cases.md): desplegar, migrar, revertir, actualizar el clúster
6. [Diagnóstico](troubleshooting.md): del síntoma a la causa
7. [Seguridad](security.md): RBAC, pods, red, secretos e imágenes
8. [Laboratorio](lab.md): catorce ejercicios y dos aplicaciones reales

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿Necesito Kubernetes? | No para un servidor: basta Docker Compose |
| ¿Deployment o StatefulSet? | Deployment, salvo que cada copia necesite identidad o disco propio |
| ¿Una base de datos en el clúster? | Prefiere un servicio administrado, o un operador |
| ¿Límite de CPU? | Requests siempre. Límite solo si necesitas aislar |
| ¿Límite de memoria? | Siempre |
| ¿Liveness comprueba la base de datos? | No. Readiness puede |
| ¿Helm o Kustomize? | Helm para distribuir, Kustomize para variantes propias |
| ¿Falló un release? | `helm history` y `helm rollback` |
