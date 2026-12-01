# Seguridad de Kubernetes

## Superficie

| Capa | Control principal |
|---|---|
| API | Autenticación, RBAC, auditoría |
| Admisión | Pod Security, ValidatingAdmissionPolicy |
| Pod | securityContext, seccomp |
| Red | NetworkPolicy, TLS |
| Datos | Cifrado en etcd, secretos externos |
| Imagen | Digest, escaneo, firma |
| Nodo | Actualizaciones, acceso mínimo, aislamiento |

## RBAC

- `Role` con recursos y verbos exactos; evita `*` y `cluster-admin`.
- Los permisos solo se suman: no hay regla de denegación.
- Una ServiceAccount por aplicación, y `automountServiceAccountToken: false` si no usa la API.

Estos permisos equivalen casi a control total:

| Permiso | Por qué |
|---|---|
| Crear pods | Puede usar cualquier ServiceAccount, Secret y volumen del namespace |
| `list` o `watch` de secrets | Devuelven el contenido, incluso sin `get` |
| `pods/exec` | Actúa con la identidad del pod |
| `escalate`, `bind`, `impersonate` | Obtiene permisos ajenos |
| `nodes/proxy` | Llega al kubelet |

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

El segundo muestra qué se rechazaría, sin cambiar nada. Un pod que cumple `restricted`:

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

`readOnlyRootFilesystem` no lo exige el nivel, pero conviene: monta un `emptyDir` en `/tmp`.

## Red

Por defecto todo se comunica con todo. Una política que selecciona un pod niega lo que no permite, solo en la dirección que declara. Las políticas se suman.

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

En `from`, dos elementos de la lista son **o**; dos selectores en el mismo elemento son **y**. Un guion de más abre el clúster. Prueba siempre que lo que debe bloquearse se bloquee, pasados unos segundos: aplicarla no es inmediato.

## Secretos

- base64 no es cifrado. Configura cifrado en etcd, idealmente con un KMS.
- En Git, solo cifrados (SOPS, Sealed Secrets) o por referencia (External Secrets).
- `kubectl create secret --from-literal` queda en tu historial: usa `--from-env-file` o `--from-file`.
- `kubectl apply` de un Secret guarda su contenido en una anotación.
- Prefiere identidad federada con la nube a llaves de larga vida.

## Imágenes

```bash
trivy image --severity HIGH,CRITICAL --exit-code 1 registry.example.com/web:1.4.0
trivy config templates/helm/app
cosign verify --certificate-identity-regexp 'https://github.com/example/.*' --certificate-oidc-issuer https://token.actions.githubusercontent.com registry.example.com/web@sha256:DIGEST
```

## Política de admisión

ValidatingAdmissionPolicy viene incluida en Kubernetes y no necesita webhook. Esta rechaza imágenes sin versión:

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

Es una credencial: modo `600`, fuera de Git, con acceso que expira. Un kubeconfig ajeno puede ejecutar programas en tu máquina (`exec`): léelo antes de usarlo.

## Pod comprometido

1. Aíslalo sin borrarlo: cambia sus etiquetas para que salga del Service, y aplícale una política que niegue todo.
2. `kubectl cordon` al nodo.
3. Guarda manifiestos, registros, eventos y auditoría.
4. Revoca la ServiceAccount y los Secrets que podía leer.
5. Si pudo escapar, reemplaza el nodo.

```bash
kubectl label pod NAME app- quarantine=true
kubectl get pod NAME -o yaml
kubectl logs NAME --all-containers --timestamps
```

Las conexiones existentes pueden sobrevivir a una política nueva, según el CNI.
