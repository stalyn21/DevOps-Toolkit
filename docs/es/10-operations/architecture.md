# Arquitectura de operaciones

## Respuesta a un incidente

```mermaid
flowchart LR
A[Alerta] --> T{¿Impacto?} -->|sí| D[Declarar] --> M[Mitigar] --> V{¿Recuperado?}
V -->|no| M
V -->|sí| P[Postmortem] --> AC[Acciones con responsable y fecha]
T -->|no| F[Corregir la alerta]
```

| Rol | Hace | No hace |
|---|---|---|
| Comandante | Decide, reparte, pide tiempos | Escribir comandos |
| Operaciones | Los únicos que cambian producción | Cambiar sin anunciarlo |
| Comunicación | Informa, cada intervalo fijo | Prometer plazos |
| Registro | Cronología con horas en UTC | Interpretar |

Una persona puede tener varios roles, salvo en un SEV1. El traspaso es explícito: "tú eres comandante" — "soy comandante".

## Estrategias de despliegue

| | Regreso | Costo | Requiere |
|---|---|---|---|
| Recreate | Lento, con corte | Mínimo | Aceptar el corte |
| Rolling | Minutos | Bajo | Que convivan dos versiones |
| Blue-green | Segundos | Doble, un tiempo | Una base compartida compatible con ambas |
| Canary | Segundos, pocos afectados | Bajo | Tráfico y métricas **por versión** |
| Flag | Inmediato | Deuda: cada flag es otro camino | Eliminarlos |

Desplegar (el código está) y liberar (los usuarios lo ven) son decisiones distintas.

```mermaid
flowchart LR
U[Usuarios] --> N[nginx]
N -->|activo| B[Blue 1.4]
N -.->|tras comprobar| G[Green 1.5]
B --> D[(Base de datos)]
G --> D
```

El orden del cambio, en [`switch.sh`](../../../templates/operations/switch.sh): esperar a que esté sana, comprobar una respuesta real **antes** de enviar tráfico, cambiar de forma atómica, validar la configuración, recargar sin cortar, comprobar por el mismo camino que los usuarios, y volver si falla.

## Apagado ordenado

```mermaid
sequenceDiagram
participant O as Orquestador
participant A as Aplicación
participant B as Balanceador
  O->>A: SIGTERM
B->>A: /ready
  A-->>B: 503
Note over A,B: sigue atendiendo: el balanceador tarda en saberlo
A->>A: deja de aceptar
A->>A: termina lo que está en curso
A-->>O: sale con 0, antes del SIGKILL
```

## Migraciones sin corte

```mermaid
flowchart LR
E[Expandir: columna nueva] --> W[Escribir en ambas] --> F[Rellenar por lotes] --> R[Leer de la nueva] --> S[Dejar de escribir la vieja] --> C[Contraer: borrarla]
```

Cada flecha es un despliegue separado que se puede deshacer. La regla: **las versiones N y N-1 del código funcionan con el esquema actual**.

## PITR

```mermaid
flowchart LR
B[Respaldo base, domingo] --> W1[WAL] --> W2[WAL] --> T((10:41:59)) -.-> X[10:42 DELETE sin WHERE]
```

El respaldo base más **todo** el WAL desde entonces recuperan cualquier instante. Un segmento que falta corta la cadena ahí. Plantillas:

- [`archive.sh`](../../../templates/operations/archive.sh): nunca incompleto, nunca sobrescrito.
- [`recover.sh`](../../../templates/operations/recover.sh): en un servidor aparte, y sin tocar el archivo del original.

## Dominios de falla

| Dominio | Qué cae junto | Mitigación |
|---|---|---|
| Proceso, máquina | Una instancia | Réplicas, repartidas |
| Zona | Un centro de datos | Tres zonas |
| Región | Todas tus zonas | Respaldo en otra, ensayado |
| Cuenta o proveedor | Todo lo anterior, a la vez | Copia en otra cuenta, con otras credenciales |
| Configuración, DNS, certificado | Todas las réplicas: la redundancia no sirve | Cambios graduales |

Busca la **dependencia común**: si el chat de incidentes, los runbooks y el acceso dependen de lo que cayó, caen también.
