# Kubernetes and Helm commands

## Context

```bash
kubectl config get-contexts
kubectl config current-context               # always, before changing something
kubectl config set-context --current --namespace=app
kubectl cluster-info
kubectl api-resources
kubectl explain deployment.spec.strategy --recursive
```

## Look

```bash
kubectl get pods -o wide --show-labels
kubectl get pods -A --field-selector=status.phase!=Running
kubectl get all,configmap,ingress,pvc,networkpolicy
kubectl describe pod NAME
kubectl get events --sort-by=.lastTimestamp
kubectl get deployment web -o yaml
kubectl get pods -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[*].image
kubectl get pods -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.qosClass}{"\n"}{end}'
kubectl get endpointslices -l kubernetes.io/service-name=web
kubectl top pods --containers                # needs metrics-server
kubectl get pods -w
```

`get all` does not include everything: ConfigMaps, Secrets, claims and policies are missing.

## Change

```bash
kubectl diff -f app.yaml
kubectl apply --dry-run=server -f app.yaml
kubectl apply -f app.yaml
kubectl apply -k overlays/production
kubectl set image deployment/web web=registry.example.com/web:1.2.3
kubectl scale deployment/web --replicas=3
kubectl label pod NAME debug=true
kubectl delete -f app.yaml
kubectl wait --for=condition=Available deployment/web --timeout=2m
```

## Rollouts

```bash
kubectl rollout status deployment/web
kubectl rollout history deployment/web
kubectl rollout undo deployment/web
kubectl rollout undo deployment/web --to-revision=2
kubectl rollout restart deployment/web
kubectl rollout pause deployment/web
kubectl rollout resume deployment/web
```

## Logs and inside

```bash
kubectl logs deployment/web --all-containers --since=10m
kubectl logs NAME --previous                 # of the container that died
kubectl logs -l app=web --prefix -f --max-log-requests=10
kubectl exec -it deployment/web -- sh
kubectl port-forward service/web 8080:80
kubectl cp NAME:/tmp/report.txt report.txt   # needs tar in the container
kubectl debug -it NAME --image=busybox:1.38 --target=web
kubectl debug NAME -it --copy-to=web-debug --image=busybox:1.38 --share-processes
kubectl run client --rm -it --restart=Never --image=busybox:1.38 -- sh
```

## Generate manifests

```bash
kubectl create deployment web --image=busybox:1.38 --dry-run=client -o yaml
kubectl create configmap settings --from-file=app.ini --dry-run=client -o yaml
kubectl create secret generic db --from-file=password=password.txt --dry-run=client -o yaml
kubectl create job check --image=busybox:1.38 --dry-run=client -o yaml -- date
kubectl create job manual --from=cronjob/report
```

## Permissions

```bash
kubectl auth whoami
kubectl auth can-i --list
kubectl auth can-i delete pods -n production
kubectl auth can-i list secrets --as=system:serviceaccount:app:reader -n app
kubectl get rolebindings,clusterrolebindings -A -o wide
```

## Nodes

```bash
kubectl get nodes -o wide
kubectl describe node NAME
kubectl cordon NAME
kubectl drain NAME --ignore-daemonsets --delete-emptydir-data --dry-run=server
kubectl uncordon NAME
kubectl taint nodes NAME dedicated=gpu:NoSchedule
```

## Helm

```bash
helm create web
helm lint --strict ./web -f production.yaml
helm template web ./web -f production.yaml
helm upgrade --install web ./web -n app --create-namespace -f production.yaml --rollback-on-failure --timeout 5m
helm upgrade web ./web -n app -f production.yaml --dry-run=server
helm list -A
helm status web -n app
helm history web -n app
helm get values web -n app --all
helm get manifest web -n app
helm rollback web 3 -n app --wait
helm uninstall web -n app
helm dependency update ./web
helm package ./web
helm push web-1.2.3.tgz oci://registry.example.com/charts
```

`--rollback-on-failure` replaces in Helm 4 the `--atomic` of Helm 3.
