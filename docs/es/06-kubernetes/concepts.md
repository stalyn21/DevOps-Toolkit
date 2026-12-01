# Conceptos de Kubernetes

## Reconciliación

No das órdenes: declaras un estado deseado. Los controladores lo comparan con la realidad y actúan hasta que coincidan, una y otra vez. Por eso borrar un pod de un Deployment solo crea otro.

```mermaid
flowchart LR
Y[Estado deseado: spec] --> C{Controlador}
R[Estado real: status] --> C
C -->|actúa| R
```

## Objetos

| Objeto | Propósito |
|---|---|
| Pod | Uno o más contenedores que comparten red y volúmenes |
| ReplicaSet | Mantiene N pods idénticos; lo crea un Deployment |
| Deployment | Versiones y actualizaciones de aplicaciones sin estado |
| StatefulSet | Pods con nombre estable y disco propio |
| DaemonSet | Un pod por nodo |
| Job, CronJob | Tareas que terminan, una vez o programadas |
| Service | Un nombre y dirección estables para pods cambiantes |
| Ingress, Gateway API | Entrada HTTP desde fuera |
| ConfigMap, Secret | Configuración |
| PersistentVolumeClaim | Una petición de disco |
| Namespace | Ámbito de nombres, permisos y cuotas |

## Etiquetas y selectores

Los objetos se encuentran por etiquetas, no por nombre. Un Service que selecciona `app: web` envía tráfico a **cualquier** pod listo con esa etiqueta en su namespace. Un selector equivocado no da error: simplemente no selecciona nada, o demasiado.

## Requests y limits

| | Request | Limit |
|---|---|---|
| Quién lo usa | El planificador, para elegir nodo | El kernel, para restringir |
| Exceso de CPU | Se reparte por peso si hay contención | Se frena: más lento, no muere |
| Exceso de memoria | Puede ser expulsado si el nodo se agota | Muere: `OOMKilled` |

El planificador mira los requests, no el uso real: un nodo puede estar "lleno" y ocioso.

| Calidad de servicio | Cuándo | Expulsión |
|---|---|---|
| Guaranteed | Requests iguales a limits, en CPU y memoria | Al final |
| Burstable | Algún request o limit | Intermedia |
| BestEffort | Ninguno | Primero |

Este orden es el resultado habitual con presión en el nodo, no una regla absoluta: la expulsión considera primero quién excede su request, luego prioridad y exceso.

## Probes

| Probe | Pregunta | Si falla |
|---|---|---|
| startup | ¿Ya arrancó? | Las otras esperan; al final reinicia |
| readiness | ¿Puede recibir tráfico ahora? | Sale del Service |
| liveness | ¿Está bloqueado sin remedio? | Se reinicia el contenedor |

Si liveness depende de la base de datos, una caída de la base reinicia todas las copias y empeora el incidente.

## Vida y final de un pod

Al borrar un pod, **a la vez** se retira su endpoint y el kubelet ejecuta `preStop` y luego envía `SIGTERM`. Los proxies tardan en enterarse, así que un pod que cierra de inmediato aún recibe peticiones. Un `preStop` con una espera corta cubre ese tiempo. Pasado `terminationGracePeriodSeconds`, que incluye a `preStop`, llega `SIGKILL`.

## Helm

- **Chart:** plantillas y valores por defecto.
- **Release:** una instalación de un chart, con nombre y namespace.
- **Revisión:** cada install, upgrade o rollback. Se guardan en Secrets, incluidos los valores.

Un upgrade compara tres estados: el release anterior, el nuevo y el real.
