#!/usr/bin/env bash
# Solves every exercise in other namespaces and another folder, so your work is not touched.
# Each one is also checked before solving it: the verification must fail.
# shellcheck disable=SC2016 # the commands are expanded in another shell
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"

ROOT=$(cd "$LAB_DIR/../.." && pwd)
CHART=$ROOT/templates/helm/app
# shellcheck source=labs/kubernetes/env.sh
source "$LAB_DIR/env.sh"
export KUBE_LAB_PREFIX=test
KUBE_LAB_WORK=$(mktemp -d)
export KUBE_LAB_WORK
cleanup() {
  kubectl get namespaces -o name | sed -n 's|^namespace/\(test-.*\)|\1|p' | xargs -r kubectl delete namespace --wait=false >/dev/null
  rm -rf "${KUBE_LAB_WORK:?}"
}
trap cleanup EXIT

exercise() { "$LAB_DIR/exercise" "$@"; }
# Inside an exercise: 'k' is kubectl in its namespace, and NS its name.
run() {
  local name=$1
  NS=test-$name bash -euo pipefail -c 'k() { kubectl -n "$NS" "$@"; }; cd "$1"; eval "$2"' _ "$KUBE_LAB_WORK/$name" "$2"
}
finished() { kubectl delete namespace "test-$1" --wait=false >/dev/null 2>&1 || true; }

solve() {
  local name=$1 reason=$2 commands=$3
  check "$name: starts" exercise start "$name"
  KUBE_LAB_TIMEOUT=10 refuse "$name: is not solved at the beginning" "$reason" exercise check "$name"
  check "$name: the solution is applied" run "$name" "$commands"
  check "$name: the solution works" exercise check "$name"
  finished "$name"
}

PROBE='sed -i "s/^          livenessProbe:/          startupProbe:\n            tcpSocket:\n              port: http\n            periodSeconds: 2\n            failureThreshold: 30\n&/" app.yaml
  k delete deployment web; k apply -f app.yaml'
CONTEXT='python3 - <<"EOF"
text = open("app.yaml").read()
pod = "      securityContext:\n        runAsNonRoot: true\n        runAsUser: 10001\n        seccompProfile:\n          type: RuntimeDefault\n"
container = "          securityContext:\n            allowPrivilegeEscalation: false\n            capabilities:\n              drop: [ALL]\n"
text = text.replace("      containers:\n", pod + "      containers:\n").replace("          ports:\n", container + "          ports:\n")
open("app.yaml", "w").write(text)
EOF
k apply -f app.yaml'
CHART_FIX='sed -i "s/^  name: web\$/  name: {{ .Release.Name }}-web/; s/app: web\$/app: {{ .Release.Name }}-web/; s/^                  name: web\$/                  name: {{ .Release.Name }}-web/
s/replicas: .*/replicas: {{ .Values.replicas }}/; s/{{ toYaml .Values.resources }}/{{- toYaml .Values.resources | nindent 12 }}/
s/^    spec:/      annotations:\n        checksum\/config: {{ .Values.greeting | sha256sum }}\n&/" chart/templates/app.yaml'

solve image "is not ready" 'k set image deployment/web web=busybox:1.37'
solve crash "is not ready" 'sed -i "s/key: GREETING/key: greeting/" app.yaml; k apply -f app.yaml'
solve service "no ready endpoints" 'sed -i "s/app: website/app: web/; s/targetPort: 80/targetPort: http/" app.yaml; k apply -f app.yaml'
solve pending "is not ready" 'sed -i "s/\"500\"/10m/" app.yaml; k apply -f app.yaml'
solve oom "is not ready" 'sed -i "s/memory: 32Mi/memory: 160Mi/" app.yaml; k apply -f app.yaml'
solve probe "is not ready" "$PROBE"
solve rollout "is not ready" 'k rollout undo deployment/web'
solve storage "not bound" 'k delete deployment db; k delete pvc data; sed -i /storageClassName/d app.yaml; k apply -f app.yaml'
solve rbac "cannot get pods" 'sed -i "s/apiGroups: \[apps\]/apiGroups: [\"\"]/; s/\[pod\]/[pods]/; s/namespace: default/namespace: $NS/" app.yaml; k apply -f app.yaml'
solve network "api does not reach" 'sed -i "s/app: backend/app: api/" app.yaml
  printf "      ports:\n        - port: 8080\n" >> app.yaml; k apply -f app.yaml'
solve security "is not ready" "$CONTEXT"
solve disruption "at least 2" 'k scale deployment/web --replicas=2'
solve helm-release "not deployed" 'helm rollback web 1 -n "$NS" --wait'
solve helm-chart "cannot be installed" "$CHART_FIX"

# Solutions that look right, but are not.
bad() {
  local description=$1 name=$2 reason=$3 commands=$4
  exercise restart "$name" >/dev/null
  run "$name" "$commands" >/dev/null 2>&1 || true
  KUBE_LAB_TIMEOUT=${5:-60} refuse "$name: $description is detected" "$reason" exercise check "$name"
  finished "$name"
}
bad "another image" image "must be busybox" 'k set image deployment/web web=busybox:latest'
bad "a fixed value" crash "ConfigMap" 'k set env deployment/web GREETING="hello from settings"'
bad "fixing only the selector" service "wrong port" 'k patch service web -p "{\"spec\":{\"selector\":{\"app\":\"web\"}}}"' 10
bad "removing the requests" pending "requests" 'k patch deployment web --type json -p "[{\"op\":\"remove\",\"path\":\"/spec/template/spec/containers/0/resources\"}]"'
bad "removing the limit" oom "memory limit" 'k patch deployment web --type json -p "[{\"op\":\"remove\",\"path\":\"/spec/template/spec/containers/0/resources/limits\"}]"'
bad "an excessive limit" oom "excessive" 'k set resources deployment/web --limits=memory=1024Mi'
bad "removing the liveness probe" probe "must be kept" 'k patch deployment web --type json -p "[{\"op\":\"remove\",\"path\":\"/spec/template/spec/containers/0/livenessProbe\"}]"'
bad "a liveness probe that is too slow" probe "within 10 seconds" 'k patch deployment web --type json -p "[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/livenessProbe/failureThreshold\",\"value\":30}]"'
bad "recreating the deployment" rollout "outage" 'k delete deployment web; k apply -f app.yaml'
bad "scaling down" rollout "3 available" 'k rollout undo deployment/web; k scale deployment/web --replicas=1'
bad "a disk that does not persist" storage "data was lost" 'k delete deployment db; k delete pvc data
  sed -i /storageClassName/d app.yaml; k apply -f app.yaml
  k patch deployment db --type json -p "[{\"op\":\"replace\",\"path\":\"/spec/template/spec/volumes/1\",\"value\":{}}]" ||
  python3 -c "
s = open(\"app.yaml\").read()
old = \"        - name: data\n          persistentVolumeClaim:\n            claimName: data\n\"
s = s.replace(old, \"        - name: data\n          emptyDir: {}\n        - name: unused\n          persistentVolumeClaim:\n            claimName: data\n\")
open(\"app.yaml\", \"w\").write(s)"
  k delete deployment db; k apply -f app.yaml'
bad "full access" rbac "secrets" 'k create rolebinding all --clusterrole=admin --serviceaccount="$NS:reader"'
bad "permission to delete" rbac "delete pods" 'k create role r --verb=get,list,delete --resource=pods; k create rolebinding r --role=r --serviceaccount="$NS:reader"'
bad "access to every namespace" rbac "other namespaces" 'k create role r --verb=get,list --resource=pods; k create rolebinding r --role=r --serviceaccount="$NS:reader"
  kubectl create clusterrole test-rbac --verb=get,list --resource=pods; kubectl create clusterrolebinding test-rbac --clusterrole=test-rbac --serviceaccount="$NS:reader"'
kubectl delete clusterrolebinding,clusterrole test-rbac --ignore-not-found >/dev/null
bad "removing the policy" network "other reaches" 'k delete networkpolicy db' 15
bad "opening every port" network "9090" 'sed -i "s/app: backend/app: api/" app.yaml; k apply -f app.yaml' 15
bad "lowering the level" security "restricted" 'kubectl label --overwrite namespace "$NS" pod-security.kubernetes.io/enforce=privileged; k rollout restart deployment/web'
bad "removing the budget" disruption "must be kept" 'k scale deployment/web --replicas=2; k delete pdb web'
bad "a budget that protects nothing" disruption "protect at least one" 'k scale deployment/web --replicas=2; k rollout status deployment/web; k patch pdb web -p "{\"spec\":{\"minAvailable\":0}}"' 10
bad "uninstalling the release" helm-release "history" 'helm uninstall web -n "$NS" --wait; helm install web chart -n "$NS" --wait'
bad "names that collide" helm-chart "'two' cannot be installed" "$CHART_FIX"'
  sed -i "0,/^  name: .*/s//  name: web/; s/^                  name: .*/                  name: web/" chart/templates/app.yaml'
bad "a change that does not restart the pods" helm-chart "does not reach" "$CHART_FIX"'; sed -i "/annotations:/d; /checksum/d" chart/templates/app.yaml' 15
bad "two releases that share pods" helm-chart "share pods" "$CHART_FIX"'
  sed -i "s/app: {{ .Release.Name }}-web/app: web/" chart/templates/app.yaml' 15
bad "removing the resources" helm-chart "resources are not applied" "$CHART_FIX"'; sed -i "/toYaml .Values.resources/s/.*/            {}/" chart/templates/app.yaml'
refuse "start does not overwrite your work" "already exists" exercise start image
refuse "unknown exercises are rejected" "unknown exercise" exercise start ../x

# The chart.
refuse "chart: requires an image" "image" helm template x "$CHART"
refuse "chart: rejects the latest tag" "/image/tag" helm template x "$CHART" --set image.repository=x,image.tag=latest
refuse "chart: rejects running as root" "runAsUser" helm template x "$CHART" --set image.repository=x,image.tag=1,runAsUser=0
check "chart: passes lint" helm lint --strict "$CHART" -f "$CHART/ci/all.yaml"
kubectl create namespace test-chart >/dev/null
kubectl label namespace test-chart pod-security.kubernetes.io/enforce=restricted >/dev/null
check "chart: the API server accepts every option" \
  bash -euo pipefail -c 'helm template x "$1" -f "$1/ci/all.yaml" | kubectl -n test-chart apply --dry-run=server -f -' _ "$CHART"

# The real applications.
W=test-web-server M=test-ml-serving-api
check "web-server: is deployed" "$LAB_DIR/app" up web-server
check "web-server: registers a user and logs in" kubectl -n $W exec deployment/web-server -- node -e '
  const call = (path, body) => fetch("http://web-server/api/v1/auth/" + path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const email = `user${Date.now()}@example.com`, password = "a long test password";
  (async () => {
    const one = await call("register", { firstName: "A", lastName: "B", email, password });
    const two = await call("login", { email, password });
    if (one.status !== 201 || two.status !== 200) throw new Error(`${one.status} ${two.status}`);
  })().catch((error) => { console.error(error); process.exit(1); });'
kubectl create namespace $M-other >/dev/null
for namespace in $W $M-other; do
  kubectl -n "$namespace" apply -f - >/dev/null <<'Y'
apiVersion: v1
kind: Pod
metadata: { name: client }
spec:
  terminationGracePeriodSeconds: 1
  securityContext: { runAsNonRoot: true, runAsUser: 10001, seccompProfile: { type: RuntimeDefault } }
  containers:
    - name: client
      image: busybox:1.37
      command: [sleep, "3600"]
      securityContext: { allowPrivilegeEscalation: false, capabilities: { drop: [ALL] } }
Y
  kubectl -n "$namespace" wait --for=condition=Ready pod/client --timeout=60s >/dev/null
done
check "web-server: the application is reached from its namespace" kubectl -n $W exec client -- wget -qO- -T 3 http://web-server/health/ready
# The network takes a moment to apply a policy.
for _ in {1..10}; do
  kubectl -n $M-other exec client -- wget -qO- -T 3 http://web-server.$W/health/ready >/dev/null 2>&1 || break
  sleep 1
done
refuse "web-server: another namespace does not reach the application" "timed out" \
  kubectl -n $M-other exec client -- wget -qO- -T 3 http://web-server.$W/health/ready
refuse "web-server: another pod does not reach the database" "timed out" kubectl -n $W exec client -- nc -w 3 -v mongo 27017
kubectl -n $W exec client -- sh -c 'touch /tmp/on; while [ -e /tmp/on ]; do
  if wget -qO /dev/null -T 3 http://web-server/health/ready; then echo ok; else echo fail; fi; sleep 0.1; done >/tmp/results 2>/dev/null' &
loop=$!
sleep 2
check "web-server: a rollout finishes" bash -c "kubectl -n $W rollout restart deployment/web-server && kubectl -n $W rollout status deployment/web-server --timeout=3m"
kubectl -n $W exec client -- rm /tmp/on
wait "$loop" || true
check "web-server: the rollout loses no request" kubectl -n $W exec client -- \
  sh -c 'cat /tmp/results | sort | uniq -c; test "$(grep -c ok /tmp/results)" -gt 50 && ! grep -q fail /tmp/results'
# The generation only changes with the specification. The pods of the rollout may still be ending.
check "web-server: deploying again changes nothing" bash -euo pipefail -c '
  generation() { kubectl -n '$W' get deployment web-server -o "jsonpath={.metadata.generation}"; }
  "$0" up web-server; before=$(generation); "$0" up web-server; test "$before" = "$(generation)"' "$LAB_DIR/app"

PREDICT='
import json, os, sys, urllib.error, urllib.request
row = dict(amount=700, customer_age=40, distance_km=50, transactions_24h=1, amount_24h=30,
           category="shopping_net", hour=23, iso_weekday=3)
request = urllib.request.Request("http://ml-serving-api/v1/predictions", json.dumps({"transactions": [row]}).encode(),
    {"Content-Type": "application/json", "X-API-Key": os.environ["API_KEY"] if len(sys.argv) == 1 else "wrong"})
try:
    print(urllib.request.urlopen(request, timeout=10).read().decode())
except urllib.error.HTTPError as error:
    sys.exit(f"HTTP {error.code}")'
check "ml-serving-api: is deployed" "$LAB_DIR/app" up ml-serving-api
check "ml-serving-api: predicts" kubectl -n $M exec deployment/ml-serving-api -- python -c "$PREDICT"
refuse "ml-serving-api: rejects a wrong key" "HTTP 401" kubectl -n $M exec deployment/ml-serving-api -- python -c "$PREDICT" wrong
models() { kubectl -n $M exec deployment/ml-serving-api -c app -- sh -c 'ls /models; cat /models/current.json'; }
before=$(models)
kubectl -n $M delete pod -l app.kubernetes.io/name=app >/dev/null
kubectl -n $M rollout status deployment/ml-serving-api --timeout=3m >/dev/null
check "ml-serving-api: the model survives recreating the pod" test "$before" = "$(models)"
refuse "ml-serving-api: the file system is read-only" "Read-only" kubectl -n $M exec deployment/ml-serving-api -c app -- touch /app/x
finish
