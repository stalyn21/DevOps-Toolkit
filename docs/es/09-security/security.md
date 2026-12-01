# Asegurar el pipeline y responder

## El CI es producción

Quien controla el CI controla lo que se despliega. Tiene secretos, escribe en el registro y ejecuta código de desconocidos (tus dependencias).

| Riesgo | Control |
|---|---|
| Un pull request ejecuta código con secretos | `pull_request`, aprobación para colaboradores nuevos |
| Texto de un issue que se ejecuta | Variables de entorno, nunca `${{ }}` en scripts |
| Una action comprometida | Commit fijo, permisos mínimos, salida restringida |
| Una dependencia que roba variables | Instalar y publicar en jobs distintos |
| Una caché envenenada | Sin caché en el job que publica |
| Un runner persistente | Efímero |
| Workflow modificado | CODEOWNERS en `.github/`, revisión obligatoria |

## Las herramientas de seguridad también son dependencias

Corren con acceso a todo. Ha habido escáneres y sus actions comprometidos: tags movidos hacia código malicioso que robaba los secretos del CI.

- Fijadas por digest o checksum, y verificadas.
- En un job sin secretos y con permiso de lectura.
- Espera unos días antes de adoptar una versión.
- Sin red, si pueden trabajar así.

El laboratorio lo aplica: ver [`fetch.sh`](../../../labs/security/fetch.sh).

## Proteger las claves

| Clave | Dónde |
|---|---|
| Firma de imágenes | Sin claves (OIDC), o un KMS |
| Autoridad raíz | Desconectada, HSM |
| Autoridad intermedia | KMS o HSM |
| Firma de commits | Llave física |
| Recuperación | Dos personas, en lugares distintos |

Prueba la recuperación. Una clave perdida sin copia también es un incidente.

## Detectar

- Uso de una credencial desde un lugar nuevo o a una hora inusual.
- **Tokens canario:** credenciales que nadie usa, colocadas donde se robarían. Cualquier uso es una alarma.
- Cambios en permisos, rulesets, webhooks y deploy keys.
- Entradas en el registro de transparencia con tu identidad que no hiciste.
- Conexiones de salida del CI hacia destinos desconocidos.

## Responder

```mermaid
flowchart LR
D[Detectar] --> C[Contener] --> E[Erradicar] --> R[Recuperar] --> L[Aprender]
C -.->|preservar evidencia| E
```

1. **Nombra a alguien al mando**, y un canal que el atacante no lea.
2. **Anota todo** con la hora, en UTC.
3. **Preserva** antes de limpiar: snapshots, logs, memoria.
4. **Contén** de la forma menos destructiva: aislar, revocar, bloquear.
5. **Alcance:** qué se podía alcanzar con lo robado. Supón que se alcanzó.
6. **Erradica** la vía de entrada, no solo el síntoma. Reconstruye; no limpies.
7. **Notifica:** puede haber plazos legales. Involucra pronto a quien lo decide.
8. **Aprende** sin culpas: ¿qué lo habría impedido o detectado antes?

## Una dependencia maliciosa

1. No la ejecutes de nuevo, ni para estudiarla.
2. ¿Quién la instaló? Busca la versión en lockfiles, SBOM y logs del CI.
3. Revoca **todo** lo que esas máquinas podían leer: CI, desarrolladores, registros, nube.
4. Fija la versión anterior, y limpia las cachés.
5. ¿Publicaste algo desde entonces? Retíralo y avisa.

## Lista mínima

- [ ] MFA para todos, resistente a phishing para quien administra
- [ ] Nadie publica directo en `main`
- [ ] Escaneo de secretos con protección de push
- [ ] CI con permisos mínimos, actions fijadas y OIDC
- [ ] Lockfiles con hashes, y actualizaciones automáticas
- [ ] SBOM, firma y **verificación** antes de desplegar
- [ ] Respaldos que el atacante no pueda borrar, y restaurados este trimestre
- [ ] Plan de respuesta ensayado este año
