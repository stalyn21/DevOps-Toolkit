# Casos de uso de seguridad

## Impedir que se publiquen secretos

Copia [`gitleaks.toml`](../../../templates/security/gitleaks.toml) y cambia el prefijo. Tres barreras, porque cada una se puede saltar:

```bash
gitleaks git . --pre-commit --staged --redact --config gitleaks.toml   # 1. antes del commit
gitleaks git . --redact --config gitleaks.toml                         # 2. en el CI
gh repo edit --enable-secret-scanning --enable-secret-scanning-push-protection   # 3. en GitHub
```

## Se publicó un secreto

1. **Revócalo y reemplázalo.** Los minutos importan: hay bots vigilando los repositorios públicos.
2. Revisa su uso desde que se publicó.
3. Busca copias: forks, clones, cachés, logs, imágenes.
4. Limpia la historia si vale la pena: ver [Git](../03-git/security.md).
5. Añade la regla que lo habría detectado.

## Rotar sin corte

```mermaid
flowchart LR
A[Crear el nuevo] --> B[El servidor acepta ambos] --> C[Los clientes cambian] --> D[Nadie usa el anterior] --> E[Revocar el anterior]
```

Mide el uso del anterior antes de revocarlo. La primera rotación se hace con calma, no durante un incidente.

## Compartir secretos en Git

Con [`sops.yaml`](../../../templates/security/sops.yaml) copiado como `.sops.yaml`:

```bash
age-keygen -o ~/.config/sops/age/keys.txt
sops encrypt -i secrets.yaml
git add .sops.yaml secrets.yaml
```

Cuando alguien se va:

```bash
# 1. Quita la clave pública de .sops.yaml
sops updatekeys -y secrets.yaml
sops rotate -i secrets.yaml
# 2. Cambia los propios secretos: esa persona los conocía, y Git conserva la versión anterior
```

`updatekeys` no cambia qué campos se cifran. Para aplicar un `encrypted_regex` nuevo, descifra y vuelve a cifrar.

## Firmar y verificar una versión

```bash
digest=$(docker buildx imagetools inspect registry.example.com/shop:1.4.0 --format '{{.Manifest.Digest}}')
syft "registry.example.com/shop@$digest" -o cyclonedx-json=sbom.json
cosign sign --yes -a environment=production "registry.example.com/shop@$digest"
cosign attest --yes --type cyclonedx --predicate sbom.json "registry.example.com/shop@$digest"
```

Antes de desplegar, con [`verify-image.sh`](../../../templates/security/verify-image.sh):

```bash
image=$(REPOSITORY=registry.example.com/shop COSIGN_KEY=cosign.pub ./verify-image.sh "registry.example.com/shop@$digest")
kubectl set image deployment/shop "shop=$image"
```

## Evaluar un aviso

1. ¿Lo uso? Busca en el SBOM de **lo desplegado**, no en el código.
2. ¿Mi versión está en el rango? Por número: `1.10.0` es posterior a `1.9.3`.
3. ¿El aviso está vigente, o fue retirado?
4. ¿Hay un VEX del proveedor? Solo `not_affected` **con justificación** lo descarta.
5. ¿Es alcanzable y está expuesto? ¿Se está explotando?
6. Decide: actualizar, mitigar, o aceptar con responsable y fecha. Anota por qué.

```bash
jq -r '.components[] | select(.name == "libxml2") | "\(.name) \(.version)"' sbom.json
curl -fsS https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json | jq '.vulnerabilities[] | select(.cveID == "CVE-2024-3094")'
curl -fsS 'https://api.first.org/data/v1/epss?cve=CVE-2024-3094' | jq '.data'
```

## Emitir certificados internos

Para un servicio, una autoridad local con OpenSSL, como en el ejercicio `certificate`. Para varios, algo que los renueve solo: step-ca, cert-manager o el de tu nube.

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: shop
spec:
  secretName: shop-tls
  duration: 720h
  renewBefore: 240h
  privateKey: { algorithm: ECDSA, size: 256, rotationPolicy: Always }
  dnsNames: [shop.example.com]
  usages: [server auth]
  issuerRef: { name: internal, kind: ClusterIssuer }
```

## Credenciales sin secretos en el CI

```yaml
permissions:
  id-token: write
  contents: read
```

En la nube, la condición debe fijar repositorio **y** rama o entorno:

```json
{"StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com", "token.actions.githubusercontent.com:sub": "repo:example/shop:environment:production"}}
```

## Recibir reportes de vulnerabilidades

[`SECURITY.md`](../../../templates/security/SECURITY.md) en el repositorio, y el reporte privado activado:

```bash
gh api -X PUT repos/OWNER/REPO/private-vulnerability-reporting
```
