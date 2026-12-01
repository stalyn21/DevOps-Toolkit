# Kubernetes and Helm lab

## Environment

A cluster of one node created with [kind](https://kind.sigs.k8s.io), inside your Docker. It requires `kind`, `kubectl`, `helm` 4 and `jq`, around 2 GB of memory and internet to download images.

- Its kubeconfig and the caches of `kubectl` and `helm` are in `labs/kubernetes/work`. Your `~/.kube` is not read or changed.
- **The node is a privileged container**, because that is how kind works. The other labs do not need it. Its API only listens on `127.0.0.1`.
- `reset` deletes only the cluster it created.

```bash
./lab up kubernetes
./lab shell kubernetes
```

In that terminal `kubectl` and `helm` point to the lab:

```bash
exercise list
exercise start service
cd service                                   # you are in labs/kubernetes/work
kubectl -n lab-service get pods,services,endpointslices
kubectl -n lab-service apply -f app.yaml     # after editing it
exercise check service
exercise restart service                     # discards your attempt
```

## Exercises

| Exercise | Problem | Level |
|---|---|---|
| `image` | The image cannot be downloaded | Basic |
| `crash` | It restarts again and again | Basic |
| `service` | Pods work, the service does not | Basic |
| `pending` | It is never scheduled | Basic |
| `oom` | It is killed for memory | Intermediate |
| `probe` | Restarted before finishing its start | Intermediate |
| `rollout` | A faulty version does not finish deploying | Intermediate |
| `storage` | A disk that does not exist | Intermediate |
| `disruption` | The node cannot be drained | Intermediate |
| `helm-release` | A failed upgrade | Intermediate |
| `rbac` | Minimum permissions | Advanced |
| `network` | Only one application reaches the database | Advanced |
| `security` | Pods rejected by the security level | Advanced |
| `helm-chart` | A chart with several defects | Advanced |

The verification looks at the real behavior, and rejects the shortcuts that would cause harm: removing limits or probes, granting `admin`, deleting the policy or uninstalling the release.

## Real applications

They are built from their public repositories, at a fixed version, and deployed with the chart of `templates/helm/app` in namespaces with the `restricted` level:

```bash
app up web-server
app up ml-serving-api
kubectl -n lab-web-server get all
kubectl -n lab-web-server port-forward service/web-server 8080:80
```

```mermaid
flowchart LR
  C[port-forward] --> W[web-server x2] -->|NetworkPolicy| M[(MongoDB)]
  D[port-forward] --> A[ml-serving-api] --> V[(Models)]
```

Things to try:

- Delete a pod while you send requests.
- Deploy a tag that does not exist, and watch `--rollback-on-failure`.
- Try to reach MongoDB from another pod.
- Delete the `ml-serving-api` pod and check that it does not train again.

```bash
app down web-server
app down ml-serving-api
```

## Hints

<details>
<summary>image, crash, pending, oom</summary>

`kubectl describe pod` and `kubectl logs --previous`. In `crash`, compare the keys of the ConfigMap. In `oom`, the program handles 80 MB.

</details>

<details>
<summary>service, network</summary>

`kubectl get endpointslices`, and compare labels, selectors **and** ports.

</details>

<details>
<summary>probe, rollout, disruption</summary>

See [probes](concepts.md#probes). A rollout has a history. A budget needs more copies than the ones it protects.

</details>

<details>
<summary>storage</summary>

`kubectl get storageclass`. The class of a claim cannot be changed: it has to be created again.

</details>

<details>
<summary>rbac, security</summary>

`kubectl auth can-i`, and [Pod Security](security.md#pod-security). There are three errors in `rbac`.

</details>

<details>
<summary>helm-release, helm-chart</summary>

`helm history`. For the chart, `helm lint` and `helm template`; then install it twice and change the greeting.

</details>

## Verify and clean up

From your machine:

```bash
./lab test kubernetes
./lab down kubernetes                        # stops the cluster, keeping it
./lab reset kubernetes                       # deletes it, and your solutions
```

The test takes a long time, uses other namespaces and does not touch your solutions. The images `kindest/node`, `toolkit-web-server` and `toolkit-ml-serving-api` stay in your Docker.
