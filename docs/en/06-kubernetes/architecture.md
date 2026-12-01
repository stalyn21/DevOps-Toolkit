# Kubernetes architecture

## Components

```mermaid
flowchart TD
  U[kubectl, Helm, CI] --> A[API server]
  subgraph CP[Control plane]
    A <--> E[(etcd)]
    S[Scheduler] --> A
    M[Controllers] --> A
  end
  subgraph N[Node]
    K[kubelet] --> R[containerd]
    P[kube-proxy / CNI]
  end
  K --> A
  P --> A
```

| Component | If it fails |
|---|---|
| API server | There are no changes; what is running continues |
| etcd | The state is lost if there is no backup |
| Scheduler | New pods stay `Pending` |
| Controllers | What fails is not replaced |
| kubelet | The node becomes `NotReady` and its pods are moved after a while |

## Path of a change

```mermaid
flowchart LR
  K[kubectl apply] --> N[Authentication] --> Z[RBAC] --> M[Mutating admission] --> V[Validation] --> E[(etcd)] --> C[Controllers] --> S[Scheduler] --> L[kubelet]
```

## Network

Every pod has an IP and reaches any other without NAT. The CNI implements it, and also NetworkPolicy: **if the CNI does not support it, policies are accepted and do nothing**.

| Service | Reachable from |
|---|---|
| ClusterIP | Inside the cluster |
| Headless (`clusterIP: None`) | DNS returns the IP of each pod |
| NodePort | A port on every node |
| LoadBalancer | An external balancer |

```mermaid
flowchart LR
  I[Internet] --> L[Load balancer] --> G[Ingress / Gateway] --> S[Service] --> P1[Ready pod]
  S --> P2[Ready pod]
```

A name resolves as `service`, `service.namespace` or `service.namespace.svc.cluster.local`. A Service balances connections, not requests: with HTTP/2 or gRPC a long connection always goes to the same pod.

For new projects prefer the Gateway API: the Ingress API is stable but no longer evolves. Both need a controller installed.

## Storage

```mermaid
flowchart LR
  P[Pod] --> C[PVC] --> V[PV] --> D[(Disk)]
  S[StorageClass] -->|creates| V
```

| Mode | Meaning |
|---|---|
| ReadWriteOnce | One **node** writes: several of its pods can share it |
| ReadWriteOncePod | Only one pod writes |
| ReadWriteMany | Several nodes write; it needs shared storage |

With `WaitForFirstConsumer`, a claim is `Pending` until a pod uses it: that is not a failure. With `reclaimPolicy: Delete`, deleting the claim deletes the data.

## Deployment strategies

| Strategy | Advantage | Cost |
|---|---|---|
| RollingUpdate | Included, without an outage if probes are right | Two versions coexist |
| Recreate | Versions never coexist | There is an outage |
| Blue-green | Instant return | Twice the resources |
| Canary | Limits the impact | Needs metrics and traffic control |

## High availability

- Three control plane nodes: etcd needs a majority.
- Copies spread by node and zone with `topologySpreadConstraints`.
- `PodDisruptionBudget` for maintenance. It does not protect from a node failure.
- Spare capacity for a whole node to fall.

## Scaling

| Scaler | Changes | Consider |
|---|---|---|
| HPA | Number of pods | Needs metrics-server and requests |
| VPA | Requests | Do not combine with HPA on the same metric |
| KEDA | Pods according to events, down to zero | For queues and consumers |
| Node autoscaler | Number of nodes | Takes minutes: keep some margin |
