# Kubernetes and Helm troubleshooting

## Method

```mermaid
flowchart TD
  A{Is the pod scheduled?} -->|no| P[Pending: describe]
  A -->|yes| B{Does the container start?}
  B -->|no| I[Image, configuration, volume]
  B -->|yes| C{Does it keep running?}
  C -->|no| L[logs --previous, exit code]
  C -->|yes| D{Is it ready?}
  D -->|no| R[readiness]
  D -->|yes| E{Does the Service have endpoints?}
  E -->|no| S[selector, port]
  E -->|yes| N[NetworkPolicy, DNS, Ingress]
```

```bash
kubectl get pods -o wide
kubectl describe pod NAME
kubectl logs NAME --previous
kubectl get events --sort-by=.lastTimestamp
```

Events are kept for about an hour: look at them first.

## Pending

| Event | Cause |
|---|---|
| `Insufficient cpu` / `memory` | Requests greater than what is free on every node |
| `untolerated taint` | A toleration is missing |
| `didn't match node affinity/selector` | No node has that label |
| `unbound immediate PersistentVolumeClaims` | Wrong StorageClass, or no provisioner |
| Without events | The scheduler is not running, or another one was requested |

```bash
kubectl describe node NAME
kubectl get storageclass
kubectl describe pvc NAME
```

## There are no pods

The ReplicaSet cannot create them: quota, admission, or Pod Security. The Deployment only says that it is not progressing:

```bash
kubectl describe replicaset -l app=web
kubectl get resourcequota
```

## ImagePullBackOff

```bash
kubectl describe pod NAME
kubectl get pod NAME -o jsonpath='{.spec.containers[*].image}'
```

Wrong name or tag, private registry without `imagePullSecrets`, another architecture, or rate limit. In kind, a local image must be loaded with `kind load docker-image`, and not use `imagePullPolicy: Always`.

## CreateContainerConfigError

A referenced ConfigMap or Secret, or one of its keys, does not exist:

```bash
kubectl describe pod NAME
kubectl get configmap settings -o jsonpath='{.data}'
```

## CrashLoopBackOff

It is not a cause, but the wait between restarts. Look for why it ended:

```bash
kubectl logs NAME --previous
kubectl get pod NAME -o jsonpath='{.status.containerStatuses[0].lastState.terminated}'
```

| Code | Usual meaning |
|---|---|
| 0 | It finished: a service must stay in the foreground |
| 1 | Application error: read its logs |
| 126, 127 | Without execution permission, or the command does not exist |
| 137 | `SIGKILL`: memory, failed liveness or grace period exhausted |
| 139 | Invalid memory access |
| 143 | `SIGTERM`: it was asked to stop |

## OOMKilled

```bash
kubectl get pod NAME -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}'
kubectl top pod NAME --containers
```

Measure before raising the limit: a leak only takes longer. An `emptyDir` with `medium: Memory` also counts.

## It restarts without an error

`Liveness probe failed` in the events: too strict, or the application starts slowly. Add `startupProbe` instead of removing it.

## The Service does not answer

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
kubectl get pods --show-labels
kubectl get service web -o jsonpath='{.spec.selector} {.spec.ports}'
kubectl run client --rm -it --restart=Never --image=busybox:1.38 -- wget -qO- -T 3 http://web
```

- Without endpoints: the selector does not match, or no pod is ready.
- With endpoints, but refused: wrong `targetPort`, or the application listens on `127.0.0.1`.
- It does not resolve: CoreDNS, or another namespace is missing in the name.
- Timeout: NetworkPolicy. Remember to allow DNS if you restrict egress.

## Forbidden

```bash
kubectl auth can-i get pods --as=system:serviceaccount:app:reader -n app -v=6
kubectl get rolebinding -n app -o yaml
```

Usual errors: `apiGroups` (pods are in `""`, deployments in `apps`), singular resource names, or the namespace of the subject.

## Stuck rollout

```bash
kubectl rollout status deployment/web
kubectl get replicasets -l app=web
kubectl describe deployment web
```

With `maxUnavailable: 0` the previous version keeps serving. Roll back first and investigate later.

## Namespace or pod stuck in Terminating

A finalizer waits for a controller that does not answer:

```bash
kubectl get namespace app -o jsonpath='{.status.conditions}'
kubectl api-resources --verbs=list --namespaced -o name | xargs -n 1 kubectl get -n app --ignore-not-found --show-kind
kubectl get apiservices
```

Fix the controller. Removing the finalizer by hand can leave orphan resources outside the cluster. Forcing the deletion of a StatefulSet pod can create two writers.

## Node NotReady

```bash
kubectl describe node NAME
kubectl get lease -n kube-node-lease
```

On the node: `systemctl status kubelet`, `journalctl -u kubelet`, disk, memory and certificates.

## Helm errors

| Message | Solution |
|---|---|
| `another operation is in progress` | Confirm that nobody deploys, and roll back |
| `cannot be imported into the current release` | The object exists and is not from Helm: delete it or adopt it |
| `field is immutable` | A selector or claim changed: recreate it with a plan |
| `YAML parse error` | Indentation: `helm template --debug` |
| `values don't meet the specifications of the schema` | Read the path it indicates |
