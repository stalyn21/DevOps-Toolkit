# Operaciones

Operar es cumplir una promesa mientras todo cambia: versiones, datos, carga y personas. Los sistemas van a fallar; lo que se diseña es cuánto falla, qué tan pronto te enteras y cuánto tarda la recuperación.

1. [Conceptos](concepts.md): fiabilidad, incidentes, RPO, RTO y resiliencia
2. [Arquitectura](architecture.md): despliegues, migraciones, respaldos y dominios de falla
3. [Comandos](commands.md): PostgreSQL, nginx, procesos e incidentes
4. [Buenas prácticas](best-practices.md): reintentos, timeouts, respaldos, guardias y postmortems
5. [Casos de uso](use-cases.md): un incidente, una recuperación, una migración, un simulacro
6. [Diagnóstico](troubleshooting.md): del síntoma a la mitigación
7. [Seguridad](security.md): acceso de emergencia, y respaldos que sobreviven a un ataque
8. [Laboratorio](lab.md): doce fallas de producción, con PostgreSQL y nginx reales

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿Falla tras un despliegue? | **Primero revierte**, investiga después |
| ¿Hay respaldo? | Solo si lo restauraste |
| ¿Una réplica reemplaza al respaldo? | No: también replica el DELETE |
| ¿Reintentar? | Solo si es seguro repetir, con límite, backoff y jitter |
| ¿Qué timeout? | Menor que el de quien te llama. Nunca infinito |
| ¿Renombrar una columna? | En varios despliegues: expandir, migrar, contraer |
| ¿Blue-green, canary o rolling? | Rolling por defecto; canary con tráfico y métricas; blue-green para volver de inmediato |
| ¿Quién tuvo la culpa? | Pregunta qué lo permitió |
