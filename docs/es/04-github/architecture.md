# Arquitectura de GitHub

## De un cambio a producción

```mermaid
flowchart LR
B[Rama] --> PR[Pull request]
PR --> CI[CI: lint, tests, build, escaneo]
PR --> R[Revisión y CODEOWNERS]
CI --> G{Reglas}
  R --> G
  G --> M[main]
M --> A[Artefacto inmutable]
  A --> S[Staging]
S --> E{Aprobación}
E --> P[Producción]
```

**Construye una vez y promueve el mismo artefacto.** Si cada entorno reconstruye, lo que probaste no es lo que despliegas.

## Anatomía de un workflow

```mermaid
flowchart TB
E[Evento] --> W[Workflow: permisos y concurrencia]
W --> J1[Job test: matriz]
  W --> J2[Job build]
J1 --> J3[Job deploy: needs y environment]
  J2 --> J3
```

## Frontera de confianza

El origen del código decide qué puede hacer:

| Evento | Workflow y código de | Secretos | Token |
|---|---|---|---|
| `push` | Tu repositorio | Sí | Lo declarado |
| `pull_request` de tu repositorio | La propuesta | Sí | Lo declarado |
| `pull_request` de un fork | La propuesta | **No** | Solo lectura |
| `pull_request_target` | El repositorio base | **Sí** | Puede escribir |
| `workflow_run` | La rama por defecto | **Sí** | Puede escribir |

El peligro de los dos últimos es mezclar privilegios con datos no confiables: descargar el código del fork o usar sus artefactos.

## OIDC

```mermaid
sequenceDiagram
  participant J as Job
  participant G as GitHub
participant C as Nube
J->>G: Solicita una identidad
G->>J: Token firmado: repositorio, rama, environment
J->>C: Presenta el token
Note over C: Verifica firma y condiciones
C->>J: Credencial temporal
```

No se guarda ninguna llave en GitHub. La seguridad depende de las condiciones que pongas en la nube: si aceptan cualquier rama, cualquier rama puede desplegar.

## Reutilización

| Mecanismo | Reutiliza | Elígelo cuando |
|---|---|---|
| Matriz | El mismo job con otros valores | Varias versiones o sistemas |
| Composite action | Pasos | La misma preparación en varios jobs |
| Workflow reutilizable | Jobs completos | El mismo pipeline en varios repositorios |

## Runners alojados o propios

| | De GitHub | Propios |
|---|---|---|
| Aislamiento | Máquina nueva en cada job | Depende de ti |
| Red privada | No, por defecto | Sí |
| Mantenimiento | Ninguno | Parches, capacidad, seguridad |
| Repositorios públicos | Sí | **No:** un fork podría ejecutar código en tu red |
