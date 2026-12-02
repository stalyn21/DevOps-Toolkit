# Conceptos de operaciones

## Fiabilidad

| Término | Significado |
|---|---|
| SLI | Lo que se mide: proporción de peticiones buenas |
| SLO | El objetivo interno: 99.9% en 30 días |
| SLA | El contrato con el cliente, con consecuencias. Más holgado que el SLO |
| Presupuesto de error | Lo que el SLO permite fallar |
| Toil | Trabajo manual y repetitivo que crece con el servicio |

| SLO | En 30 días |
|---|---|
| 99% | 7 h 12 min |
| 99.9% | 43 min |
| 99.95% | 21 min 36 s |
| 99.99% | 4 min 19 s |

Con presupuesto se asumen riesgos; sin él, la estabilidad va primero. Las disponibilidades en serie se multiplican: cinco dependencias de 99.9% dan como máximo 99.5%.

## Los tiempos de un incidente

```mermaid
flowchart LR
S[Inicio] -->|MTTD| D[Detección] -->|MTTA| A[Atención] -->|diagnóstico| M[Mitigación] --> R[Resolución]
```

- **Mitigar** es que los usuarios dejen de sufrir: revertir, apagar un flag, desviar tráfico.
- **Resolver** es que la causa ya no exista. Puede ser días después.
- Los promedios esconden: diez incidentes de 5 minutos y uno de 10 horas promedian una hora. Mira cada uno.

## Severidad

| Nivel | Criterio | Respuesta |
|---|---|---|
| SEV1 | Pérdida de datos, seguridad, o la función principal caída para todos | Ahora, a cualquier hora, con comandante |
| SEV2 | Una función importante degradada, o muchos usuarios | Ahora |
| SEV3 | Impacto limitado, con alternativa | Horario laboral |

Se decide por **impacto en los usuarios**, no por lo difícil que sea. Ante la duda, la más alta: bajarla es barato.

## RPO y RTO

- **RPO:** cuántos datos se pueden perder. Un respaldo diario tiene un RPO de hasta 24 horas, más lo que tarda.
- **RTO:** cuánto hasta que vuelva a funcionar. Incluye darse cuenta, decidir, encontrar la clave y restaurar.

El negocio los define y un simulacro los mide. Lo que no se ha medido es un deseo.

## Respaldo, réplica y archivo

| | Protege de | No protege de |
|---|---|---|
| Réplica | Que falle una máquina | `DELETE`, una mala migración, ransomware |
| Respaldo lógico (`pg_dump`) | Errores, cambios de versión | Lo que pasó después; es lento si es grande |
| Físico + WAL (PITR) | Errores, al instante exacto | Corrupción que ya estaba ahí; otra versión mayor |
| Snapshot del volumen | Restauración rápida | Perder la cuenta o la región, si vive ahí |

**3-2-1-1-0:** tres copias, dos medios, una fuera, una inmutable y cero errores al restaurar.

## Resiliencia

| Patrón | Para qué | Error común |
|---|---|---|
| Timeout | No esperar para siempre | Más largo que el de quien llama |
| Reintento | Fallas breves | Reintentar en cada capa: 3 capas × 4 intentos = 64 peticiones |
| Backoff y jitter | Que no vuelvan todos a la vez | Backoff sin jitter: olas sincronizadas |
| Circuit breaker | Dar descanso a la dependencia, fallar pronto | Contar errores del cliente, o no dejar pasar una prueba |
| Bulkhead | Que una dependencia lenta no use todos los hilos | Un solo pool compartido |
| Descarte de carga | Atender bien a algunos, en vez de mal a todos | Colas sin límite: trabajas para clientes que ya se fueron |
| Idempotencia | Repetir sin duplicar | Guardar la clave **después** de cobrar |
| Degradación | Menos función en lugar de ninguna | Una alternativa que nadie ha probado |

## Fallas metaestables

El detonante desaparece y el sistema sigue caído, porque su propia reacción sostiene la carga: reintentos, cachés vacías, colas llenas de trabajo vencido. Reiniciar no sirve. Hay que **bajar la carga** (cortar tráfico, desactivar reintentos) hasta que se recupere, y devolverla poco a poco.

## Postmortem sin culpables

"Error humano" es donde empieza el análisis, no donde termina. Las personas hicieron lo que parecía razonable con lo que veían. Si un comando escrito por alguien con sueño puede borrar producción, el defecto es que podía.
