# Kubernetes concepts

## Reconciliation

You do not give orders: you declare a desired state. Controllers compare it with reality and act until they match, again and again. That is why deleting a pod of a Deployment only creates another one.

```mermaid
flowchart LR
  Y[Desired state: spec] --> C{Controller}
  R[Real state: status] --> C
  C -->|acts| R
```

## Objects

| Object | Purpose |
|---|---|
| Pod | One or more containers that share network and volumes |
| ReplicaSet | Keeps N identical pods; created by a Deployment |
| Deployment | Versions and updates of stateless applications |
| StatefulSet | Pods with a stable name and their own disk |
| DaemonSet | One pod per node |
| Job, CronJob | Tasks that finish, once or on a schedule |
| Service | A stable name and address for changing pods |
| Ingress, Gateway API | HTTP entry from outside |
| ConfigMap, Secret | Configuration |
| PersistentVolumeClaim | A request for a disk |
| Namespace | Scope for names, permissions and quotas |

## Labels and selectors

Objects find each other by labels, not by name. A Service that selects `app: web` sends traffic to **any** ready pod with that label in its namespace. A wrong selector gives no error: it simply selects nothing, or too much.

## Requests and limits

| | Request | Limit |
|---|---|---|
| Who uses it | The scheduler, to choose a node | The kernel, to restrict |
| CPU exceeded | Shared by weight if there is contention | Throttled: slower, not killed |
| Memory exceeded | May be evicted if the node runs out | Killed: `OOMKilled` |

The scheduler looks at the requests, not at real usage: a node can be "full" and idle.

| Quality of service | When | Evicted |
|---|---|---|
| Guaranteed | Requests equal to limits, in CPU and memory | Last |
| Burstable | Some request or limit | Intermediate |
| BestEffort | None | First |

This order is the usual result under node pressure, not an absolute rule: eviction considers first who exceeds its request, then priority and excess.

## Probes

| Probe | Question | If it fails |
|---|---|---|
| startup | Has it started? | The others wait; in the end it restarts |
| readiness | Can it receive traffic now? | It leaves the Service |
| liveness | Is it stuck beyond recovery? | The container restarts |

If liveness depends on the database, a fall of the database restarts every copy, and makes the incident worse.

## Life and end of a pod

When a pod is deleted, **at the same time** its endpoint is withdrawn and the kubelet runs `preStop` and then sends `SIGTERM`. Proxies take a while to find out, so a pod that closes immediately still receives requests. A `preStop` with a short wait covers that time. After `terminationGracePeriodSeconds`, which includes `preStop`, comes `SIGKILL`.

## Helm

- **Chart:** templates and default values.
- **Release:** an installation of a chart, with a name and a namespace.
- **Revision:** each install, upgrade or rollback. They are stored in Secrets, including the values.

An upgrade compares three states: the previous release, the new one and the real one.
