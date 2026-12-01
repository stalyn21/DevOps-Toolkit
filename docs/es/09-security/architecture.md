# Arquitectura de seguridad

## Modelo de amenazas

Cuatro preguntas, antes de escribir código y en cada cambio de diseño. Plantilla: [`threat-model.md`](../../../templates/security/threat-model.md).

1. ¿Qué estamos construyendo?
2. ¿Qué puede salir mal?
3. ¿Qué vamos a hacer?
4. ¿Lo hicimos bien?

```mermaid
flowchart LR
  subgraph I[Internet]
U[Usuario]
  end
subgraph D[Red pública]
    G[Gateway]
  end
subgraph P[Red privada]
A[API] --> B[(Base de datos)]
A --> S[Gestor de secretos]
  end
U -->|frontera 1| G -->|frontera 2| A
A -->|frontera 3| T[Tercero]
```

Las amenazas viven en las **fronteras**. Por cada flujo que cruza una, STRIDE:

| | Amenaza | Control |
|---|---|---|
| S | Suplantación | Autenticación, mTLS |
| T | Manipulación | Firmas, MAC, permisos |
| R | Repudio | Auditoría que no se puede cambiar |
| I | Divulgación | Cifrado, autorización, datos mínimos |
| D | Denegación de servicio | Límites, cuotas, aislamiento |
| E | Elevación de privilegios | Mínimo privilegio, sandbox |

## Defensa en profundidad

```mermaid
flowchart LR
W[Borde: TLS, límites] --> A[Aplicación: autorización, parámetros] --> D[Datos: permisos, cifrado] --> H[Host: aislamiento, actualizaciones] --> V[Detección y respuesta]
```

Pregunta por cada control: *si este falla, ¿qué detiene el ataque?*

## Pipeline seguro

```mermaid
flowchart LR
  C[Commit] --> P[Pull request]
P --> S[Secretos, SAST, dependencias, workflows] --> B[Construcción, efímera]
B --> M[SBOM + procedencia] --> F[Firma por digest] --> R[(Registro)]
R --> V{Verificar} -->|válida| D[Desplegar]
V -->|no válida| X[Rechazada]
```

| Etapa | Bloquea |
|---|---|
| Máquina de quien desarrolla | Secretos, antes de publicarse |
| Pull request | Código y dependencias vulnerables, revisión |
| Construcción | Lo no reproducible, con permisos de sobra |
| Registro | Lo que no está firmado |
| Despliegue | Lo que no cumple la política |
| Producción | Lo que aparece después: escaneo periódico |

## Identidad sin secretos

Una clave de larga vida en el CI es un secreto que se filtra. Con OIDC, el CI demuestra qué es y recibe una credencial de minutos:

```mermaid
sequenceDiagram
  participant C as CI
  participant G as GitHub OIDC
participant N as Nube
  C->>G: token
G-->>C: JWT (repositorio, rama, entorno)
  C->>N: JWT
N->>N: verifica emisor, audiencia y sujeto
N-->>C: credencial de 15 minutos
```

La condición sobre el **sujeto** es el control: sin ella, cualquier repositorio de GitHub puede pedir la credencial.

## Dónde guardar los secretos

| Opción | Elígela para | Considera |
|---|---|---|
| Gestor (Vault, el de tu nube) | Producción: rotación, auditoría, credenciales temporales | Un servicio crítico más |
| SOPS en Git | Equipos pequeños, GitOps | Revocar implica rotarlo todo |
| Variables del CI | Solo lo que necesita el CI | Quien modifica el workflow las lee |
| Variables de entorno | Entregar, no guardar | Se heredan y se ven en volcados |
| `.env` | Desarrollo local | Nunca en Git ni en la imagen |

## Certificados internos

Una raíz desconectada firma una intermedia, que emite certificados de días o semanas, automáticamente. Los cortos hacen innecesaria la revocación y obligan a automatizar la renovación.
