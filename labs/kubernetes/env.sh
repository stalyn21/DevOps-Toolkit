# shellcheck shell=bash
# Keeps kubectl and helm inside the lab: nothing is read from, or written to, your home.
KUBE_LAB_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/work
export KUBECONFIG=$KUBE_LAB_HOME/kubeconfig
export KUBECACHEDIR=$KUBE_LAB_HOME/.cache/kubectl
export KUBERC=off
export HELM_CACHE_HOME=$KUBE_LAB_HOME/.cache/helm
export HELM_CONFIG_HOME=$KUBE_LAB_HOME/.config/helm
export HELM_DATA_HOME=$KUBE_LAB_HOME/.local/helm
