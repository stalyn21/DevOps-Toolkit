# Buenas prácticas de GitHub

## Repositorio

- `README` que explique qué es, cómo ejecutarlo y sus limitaciones.
- `LICENSE`: sin ella, nadie tiene permiso para reutilizar tu código.
- `CODEOWNERS` para rutas sensibles, incluida `.github/`.
- `SECURITY.md` con una vía privada para reportar vulnerabilidades.
- Archiva lo que no mantienes, en vez de dejarlo abandonado.

## Rama principal

| Regla | Equipo | Una persona |
|---|---|---|
| Sin borrado ni push forzado | Sí | Sí |
| Comprobaciones obligatorias | Sí | Si usas pull requests |
| Pull request con revisión | Sí | No: no puedes aprobar el tuyo |
| Revisión de code owners | Rutas sensibles | No |
| Commits firmados | Recomendado | Opcional |
| Historia lineal | Según tu estrategia | Opcional |

Trabajar a solas directamente en `main` es válido. El CI te avisa igual, aunque después del push.

## Pull requests

- Pequeños: un cambio de 200 líneas recibe una revisión real, uno de 2000 recibe una aprobación.
- Explica por qué, cómo lo probaste y cómo se revierte.
- En borrador hasta que esté listo para revisar.
- Al revisar, separa lo que bloquea de lo que es preferencia.

## Workflows

| Haz | Por qué |
|---|---|
| `permissions` en cada workflow | El token por defecto puede tener escritura |
| `timeout-minutes` | Por defecto un job colgado dura 6 horas |
| `concurrency` | Cancela ejecuciones obsoletas y evita dos despliegues a la vez |
| Fijar actions a un commit | Una etiqueta se puede mover |
| Fijar el sistema: `ubuntu-24.04` | `latest` cambia sin aviso |
| Lógica en scripts | Se puede ejecutar y probar en local |
| `persist-credentials: false` | El token no queda en disco para los pasos siguientes |
| Lockfiles y `npm ci`, `uv sync --frozen` | Las mismas versiones en cada ejecución |

## Costo y velocidad

1. Falla pronto: lint antes de los tests largos.
2. Paraleliza los jobs independientes.
3. Usa caché en descargas, no en resultados en los que debas confiar.
4. Cuidado con `paths` y las comprobaciones obligatorias: un workflow que no arranca deja la comprobación pendiente.
5. Los repositorios públicos tienen runners estándar gratis. Los privados consumen la cuota de tu plan.

## Cuenta

- Doble factor con passkey o llave física, y códigos de recuperación guardados.
- Correo privado en los commits, si no quieres publicar el tuyo.
- Revisa tokens, llaves y aplicaciones autorizadas cada pocos meses.
