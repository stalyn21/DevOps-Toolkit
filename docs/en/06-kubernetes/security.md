# Kubernetes security

## Surface

| Layer | Main control |
|---|---|
| API | Authentication, RBAC, audit |
| Admission | Pod Security, ValidatingAdmissionPolicy |
| Pod | securityContext, seccomp |
| Network | NetworkPolicy, TLS |
| Data | Encryption in etcd, external secrets |
| Image | Digest, scanning, signature |
| Node | Updates, minimum access, isolation |

## RBAC

- `Role` with exact resources and verbs; avoid `*` and `cluster-admin`.
- Permissions are only added: there is no deny rule.
- One ServiceAccount per application, and `automountServiceAccountToken: false` if it does not use the API.

These permissions are almost equivalent to full control:

| Permission | Why |
|---|---|
| Create pods | It can use any ServiceAccount, Secret and volume of the namespace |
| `list` or `watch` secrets | They return the content, even without `get` |
| `pods/exec` | It acts with the identity of the pod |
| `escalate`, `bind`, `impersonate` | It obtains the permissions of others |
| `nodes/proxy` | It reaches the kubelet |

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: reader
rules:
  - apiGroups: ['']
    resources: [pods]
    verbs: [get, list, watch]
```

## Pod Security

```bash
kubectl label namespace app pod-security.kubernetes.io/enforce=restricted
kubectl label --dry-run=server --overwrite namespace --all pod-security.kubernetes.io/enforce=baseline
```

The second shows what would be rejected, without changing anything. A pod that satisfies `restricted`:

```yaml
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: web
      image: registry.example.com/web:1.4.0
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities:
          drop: [ALL]
```

`readOnlyRootFilesystem` is not required by the level, but it is advisable: mount an `emptyDir` in `/tmp`.

## Network

By default everything communicates with everything. A policy that selects a pod denies what it does not allow, only in the direction it declares. Policies are added together.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
          podSelector:
            matchLabels:
              k8s-app: kube-dns
      ports:
        - { protocol: UDP, port: 53 }
        - { protocol: TCP, port: 53 }
```

In `from`, two elements of the list are **or**; two selectors in the same element are **and**. A dash more or less opens the cluster. Always test that what must be blocked is blocked, after a few seconds: applying it is not immediate.

## Secrets

- base64 is not encryption. Configure encryption in etcd, ideally with a KMS.
- In Git, only encrypted (SOPS, Sealed Secrets) or by reference (External Secrets).
- `kubectl create secret --from-literal` stays in your history: use `--from-env-file` or `--from-file`.
- `kubectl apply` of a Secret stores its content in an annotation.
- Prefer federated identity with the cloud to long-lived keys.

## Images

```bash
trivy image --severity HIGH,CRITICAL --exit-code 1 registry.example.com/web:1.4.0
trivy config templates/helm/app
cosign verify --certificate-identity-regexp 'https://github.com/example/.*' --certificate-oidc-issuer https://token.actions.githubusercontent.com registry.example.com/web@sha256:DIGEST
```

## Admission policy

ValidatingAdmissionPolicy is included in Kubernetes and needs no webhook. This one rejects images without a version:

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: image-version
spec:
  matchConstraints:
    resourceRules:
      - apiGroups: [apps]
        apiVersions: [v1]
        operations: [CREATE, UPDATE]
        resources: [deployments]
  validations:
    - expression: >-
        object.spec.template.spec.containers.all(c,
          c.image.contains('@sha256:') || (c.image.matches('.*:[^:/]+$') && !c.image.endsWith(':latest')))
      message: images need a version or a digest, and not latest
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: image-version
spec:
  policyName: image-version
  validationActions: [Deny]
  matchResources:
    namespaceSelector:
      matchLabels:
        image-version: enforce
```

## Kubeconfig

It is a credential: mode `600`, outside Git, with expiring access. A kubeconfig from someone else can run programs on your machine (`exec`): read it before using it.

## Compromised pod

1. Isolate it without deleting it: change its labels so it leaves the Service, and apply a policy that denies everything to it.
2. `kubectl cordon` the node.
3. Save manifests, logs, events and audit.
4. Revoke the ServiceAccount and the Secrets it could read.
5. If it could escape, replace the node.

```bash
kubectl label pod NAME app- quarantine=true
kubectl get pod NAME -o yaml
kubectl logs NAME --all-containers --timestamps
```

Existing connections may survive a new policy, depending on the CNI.
