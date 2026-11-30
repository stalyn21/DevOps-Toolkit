# Arquitectura de Git

## Distribuido

```mermaid
flowchart LR
subgraph A[Persona A]
A1[Repositorio completo]
  end
subgraph B[Persona B]
B1[Repositorio completo]
  end
A1 <-->|fetch / push| S[(Servidor)]
  B1 <-->|fetch / push| S
```

Cada clon completo tiene la historia. `fetch` solo descarga y nunca toca tus archivos; `pull` es `fetch` seguido de un merge o un rebase.

## Integrar cambios

```mermaid
gitGraph
  commit id: "A"
  branch feature
  commit id: "B"
  commit id: "C"
  checkout main
  commit id: "D"
  merge feature id: "M"
```

| | Merge | Rebase | Squash |
|---|---|---|---|
| Resultado | Commit con dos padres | Copias de tus commits encima | Un solo commit nuevo |
| Reescribe la historia | No | Sí | No, pero pierde los commits individuales |
| Conflictos | Una vez | Posiblemente en cada commit | Una vez |
| Úsalo en | Ramas compartidas | Tu rama sin publicar | Pull requests con commits ruidosos |

**Regla:** no reescribas commits sobre los que otras personas pudieron basar su trabajo.

## Ours y theirs

Durante un conflicto su significado cambia según la operación:

| | `--ours` | `--theirs` |
|---|---|---|
| `merge feature` en `main` | `main` | `feature` |
| `rebase main` en `feature` | `main` | tus commits |

## Estrategias de ramas

| Estrategia | Cómo funciona | Elígela cuando |
|---|---|---|
| Trunk-based | Ramas de horas, `main` siempre desplegable, feature flags | Hay buenos tests y despliegues frecuentes |
| GitHub Flow | Rama corta, pull request, merge a `main` | La mayoría de equipos web |
| Ramas de release | `main` más una rama por versión soportada | Se mantienen varias versiones a la vez |
| Git Flow | `main`, `develop`, `release`, `hotfix` | Entregas programadas. Excesivo para despliegue continuo |

Importa más la edad de las ramas que el nombre de la estrategia: cuanto más viven, más cuesta integrarlas.

## Un repositorio o varios

| | Monorepo | Varios repositorios |
|---|---|---|
| Cambio entre proyectos | Un commit | Varios coordinados |
| Permisos | Difíciles de separar | Por repositorio |
| CI | Debe detectar qué cambió | Simple |
| Código compartido | Inmediato | Paquetes versionados |
