# Conceptos de GitHub

## Niveles de acceso

En una organización, los permisos se dan a equipos. Cada nivel incluye los anteriores:

| Rol | Añade |
|---|---|
| Read | Ver, clonar y comentar |
| Triage | Gestionar issues y pull requests |
| Write | Publicar e integrar |
| Maintain | Configurar, sin acciones peligrosas |
| Admin | Seguridad, accesos y borrado |

## Credenciales

| Tipo | Alcance | Úsala para |
|---|---|---|
| Llave SSH | Todo lo que tu cuenta puede en Git | Trabajo diario |
| Deploy key | Un solo repositorio | Un servidor que solo lo lee |
| Token fine-grained | Repositorios y permisos elegidos | Scripts personales |
| Token clásico | Amplio: `repo` da acceso a todos | Evítalo |
| `GITHUB_TOKEN` | El repositorio del workflow, mientras dura el job | Actions |
| GitHub App | Identidad propia, tokens de 1 hora | Automatización entre repositorios |
| OIDC | Identidad temporal de un job | Acceso a nubes |

## Actions

| Término | Significado |
|---|---|
| Workflow | Archivo YAML en `.github/workflows` |
| Evento | Lo que lo inicia: `push`, `pull_request`, `schedule` |
| Job | Grupo de pasos en la misma máquina |
| Step | Un comando o una action |
| Runner | Máquina que ejecuta el job |
| Environment | Destino con secretos y reglas propias |
| Artifact | Archivo que se pasa entre jobs o se descarga |
| Cache | Datos reutilizables que pueden desaparecer |

Los jobs corren en paralelo y en máquinas distintas, salvo que `needs` diga otra cosa. Los steps comparten archivos, pero no variables de shell.

## Secretos y variables

`vars` son para configuración pública y `secrets` para valores confidenciales. Los logs ocultan el valor exacto de un secreto, así que sus transformaciones, como base64, pueden aparecer. Quien pueda cambiar un workflow que usa un secreto puede leerlo.

## Reglas

Definen qué se exige para cambiar una rama o etiqueta: pull request, revisiones, comprobaciones, firmas o historia lineal. Reemplazan a la protección de ramas clásica, se pueden combinar y también aplican a etiquetas. En cuentas personales, los repositorios privados requieren un plan de pago.
