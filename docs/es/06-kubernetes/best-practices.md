# Buenas prácticas de Kubernetes y Helm

Parte del chart [`templates/helm/app`](../../../templates/helm/app/values.yaml), que aplica lo siguiente y se prueba con dos aplicaciones reales.

## Cargas

- Requests de CPU y memoria, y límite de memoria, basados en mediciones.
- Informa al runtime su límite: heap de Node.js o Java, hilos de bibliotecas numéricas.
- `startupProbe` para arranques lentos, en lugar de un `initialDelaySeconds` largo.
- Al menos dos réplicas y un presupuesto que **permita** al menos una expulsión.
- `maxUnavailable: 0` con `maxSurge: 1` para no perder capacidad al actualizar.
- Apagado ordenado: `preStop`, manejar `SIGTERM`, y un periodo de gracia mayor que ambos.
- Imágenes inmutables: versión o digest, nunca `latest`.
- Registros a `stdout`, en JSON.
- `enableServiceLinks: false`: sin eso, los Services inyectan variables que pueden chocar con las tuyas.

## Configuración

| Forma | ¿Se actualiza sin reiniciar? |
|---|---|
| Variable de entorno | No |
| Volumen montado | Sí, pasado un tiempo, si la aplicación vuelve a leerlo |
| Volumen con `subPath` | No |

Para reiniciar cuando cambie, anota el pod con su checksum:

```yaml
annotations:
  checksum/config: '{{ toJson .Values.config | sha256sum }}'
```

## Migraciones

Durante una actualización conviven dos versiones. Cambia en pasos compatibles:

1. **Expandir:** añade la columna, sin quitar la anterior.
2. **Migrar:** escribe en ambas, copia los datos.
3. **Contraer:** quita la anterior en una versión posterior.

Ejecútalas en un Job, no al iniciar cada copia: varias competirían.

## Charts

- Incluye el nombre del release en cada nombre y selector, para que dos instalaciones no choquen.
- `selector` es inmutable: no incluyas la versión.
- `quote` para textos, `toYaml` con `nindent` para estructuras.
- `values.schema.json` rechaza valores inválidos antes de llegar al clúster.
- No definas `replicas` si lo controla un HPA: cada upgrade lo sobrescribiría.
- No pases secretos en los valores: quedan en la historia del release. Referencia un Secret existente.
- `helm.sh/resource-policy: keep` en los datos que deben sobrevivir a una desinstalación.
- Comprueba con `helm lint --strict`, `helm template` y `kubectl apply --dry-run=server`.

## Operación

- Todo cambio por Git. Uno manual lo revierte el siguiente despliegue.
- Un namespace por aplicación y entorno, con `ResourceQuota` y `LimitRange`.
- Clústeres separados para producción. Un namespace no es una frontera de seguridad fuerte.
- Respalda etcd **y** los volúmenes, y restáuralos con regularidad.
- Actualiza al menos cada pocos meses: cada versión menor tiene unos 14 meses de soporte.

## CronJobs

- `concurrencyPolicy: Forbid`, `activeDeadlineSeconds` y un `backoffLimit` bajo.
- Define `timeZone` explícitamente.
- Idempotente: puede ejecutarse dos veces, o ninguna.
