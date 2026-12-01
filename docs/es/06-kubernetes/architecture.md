# Arquitectura de Kubernetes

## Componentes

```mermaid
flowchart TD
  U[kubectl, Helm, CI] --> A[API server]
subgraph CP[Plano de control]
    A <--> E[(etcd)]
    S[Scheduler] --> A
M[Controladores] --> A
  end
subgraph N[Nodo]
    K[kubelet] --> R[containerd]
    P[kube-proxy / CNI]
  end
  K --> A
  P --> A
```

| Componente | Si falla |
|---|---|
| API server | No hay cambios; lo que corre continúa |
| etcd | Se pierde el estado si no hay respaldo |
| Scheduler | Los pods nuevos quedan `Pending` |
| Controladores | No se repone lo que falla |
| kubelet | El nodo queda `NotReady` y sus pods se mueven pasado un tiempo |

## Camino de un cambio

```mermaid
flowchart LR
K[kubectl apply] --> N[Autenticación] --> Z[RBAC] --> M[Admisión mutante] --> V[Validación] --> E[(etcd)] --> C[Controladores] --> S[Scheduler] --> L[kubelet]
```

## Red

Cada pod tiene una IP y alcanza a cualquier otro sin NAT. Lo implementa el CNI, y también NetworkPolicy: **si el CNI no la soporta, las políticas se aceptan y no hacen nada**.

| Service | Accesible desde |
|---|---|
| ClusterIP | Dentro del clúster |
| Headless (`clusterIP: None`) | El DNS devuelve la IP de cada pod |
| NodePort | Un puerto en cada nodo |
| LoadBalancer | Un balanceador externo |

```mermaid
flowchart LR
I[Internet] --> L[Balanceador] --> G[Ingress / Gateway] --> S[Service] --> P1[Pod listo]
S --> P2[Pod listo]
```

Un nombre se resuelve como `service`, `service.namespace` o `service.namespace.svc.cluster.local`. Un Service balancea conexiones, no peticiones: con HTTP/2 o gRPC una conexión larga va siempre al mismo pod.

Para proyectos nuevos prefiere Gateway API: la API de Ingress es estable pero ya no evoluciona. Ambas necesitan un controlador instalado.

## Almacenamiento

```mermaid
flowchart LR
P[Pod] --> C[PVC] --> V[PV] --> D[(Disco)]
S[StorageClass] -->|crea| V
```

| Modo | Significado |
|---|---|
| ReadWriteOnce | Escribe un **nodo**: varios de sus pods pueden compartirlo |
| ReadWriteOncePod | Escribe un solo pod |
| ReadWriteMany | Escriben varios nodos; necesita almacenamiento compartido |

Con `WaitForFirstConsumer`, un claim queda `Pending` hasta que un pod lo use: no es una falla. Con `reclaimPolicy: Delete`, borrar el claim borra los datos.

## Estrategias de despliegue

| Estrategia | Ventaja | Costo |
|---|---|---|
| RollingUpdate | Incluida, sin corte si los probes son correctos | Conviven dos versiones |
| Recreate | Nunca conviven versiones | Hay un corte |
| Blue-green | Retorno inmediato | El doble de recursos |
| Canary | Limita el impacto | Requiere métricas y control de tráfico |

## Alta disponibilidad

- Tres nodos de plano de control: etcd necesita mayoría.
- Copias repartidas por nodo y zona con `topologySpreadConstraints`.
- `PodDisruptionBudget` para mantenimientos. No protege de la falla de un nodo.
- Capacidad de reserva para que caiga un nodo completo.

## Escalado

| Escalador | Cambia | Considera |
|---|---|---|
| HPA | Cantidad de pods | Requiere metrics-server y requests |
| VPA | Requests | No combinar con HPA en la misma métrica |
| KEDA | Pods según eventos, hasta cero | Para colas y consumidores |
| Autoescalador de nodos | Cantidad de nodos | Tarda minutos: deja margen |
