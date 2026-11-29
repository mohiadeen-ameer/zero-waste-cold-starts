#!/usr/bin/env bash
# Deploy the startup-CPU-boost demo on OpenShift Local (CRC) and run the benchmark.
# Prereqs: crc running (cluster up), Docker Desktop running, this repo available.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

INREG="image-registry.openshift-image-registry.svc:5000"
DEMO=demo
CTRL=startup-cpu-boost-system

echo "==> 1. login"
if ! oc whoami >/dev/null 2>&1; then
  eval "$(crc oc-env)"
  oc login -u kubeadmin -p "$(crc console --credentials | awk '/kubeadmin/{print $3}')" https://api.crc.testing:6443
fi
oc version | head -2

echo "==> 2. verify pods/resize subresource (feature gate)"
oc api-resources 2>/dev/null | grep 'pods/resize' || echo "WARN: pods/resize not found — feature gate may be off"

echo "==> 3. namespaces + opt-in label"
oc new-project "$DEMO" --dry-run=client -o yaml | oc apply -f -
oc label namespace "$DEMO" startup-cpu-boost=enabled --overwrite
oc new-project "$CTRL" --dry-run=client -o yaml | oc apply -f -

echo "==> 4. build images (non-root, OpenShift-safe)"
docker build -q -t springboot-demo:v1 springboot-demo
docker build -q -t startup-cpu-boost:v4 controller

echo "==> 5. expose internal registry + push"
oc patch configs.imageregistry.operator.openshift.io/cluster --type merge -p '{"spec":{"defaultRoute":true}}'
REG=""
for _ in $(seq 1 30); do
  REG=$(oc get route -n openshift-image-registry default-route -o jsonpath='{.spec.host}' 2>/dev/null || true)
  [ -n "$REG" ] && break
  sleep 2
done
echo "registry route: $REG"
docker login -u kubeadmin -p "$(oc whoami -t)" "$REG" --tls-verify=false
docker tag springboot-demo:v1 "$REG/$DEMO/springboot-demo:v1"
docker push "$REG/$DEMO/springboot-demo:v1" --tls-verify=false
docker tag startup-cpu-boost:v4 "$REG/$CTRL/startup-cpu-boost:v4"
docker push "$REG/$CTRL/startup-cpu-boost:v4" --tls-verify=false

echo "==> 6. deploy"
oc apply -f deploy/crd.yaml
oc apply -f deploy/rbac.yaml
sed "s|startup-cpu-boost:local|$INREG/$CTRL/startup-cpu-boost:v4|" deploy/controller.yaml | oc apply -f -
bash deploy/cert-gen.sh
oc -n "$CTRL" rollout restart deploy/startup-cpu-boost
oc -n "$CTRL" rollout status deploy/startup-cpu-boost --timeout=180s || true
oc apply -f deploy/webhook.yaml
oc apply -f deploy/demo/boost-policy.yaml
sed "s|springboot-demo:v1|$INREG/$DEMO/springboot-demo:v1|" deploy/demo/springboot-boosted.yaml | oc apply -f -
sed "s|springboot-demo:v1|$INREG/$DEMO/springboot-demo:v1|" deploy/demo/springboot-control.yaml | oc apply -f -

echo "==> 7. wait for controller + demo"
oc -n "$CTRL" rollout status deploy/startup-cpu-boost --timeout=180s || true
oc -n "$CTRL" get pods
sleep 3
oc -n "$DEMO" get pods

echo "==> 8. benchmark (scale to 0 first, then run each variant)"
oc -n "$DEMO" scale deployment/springboot-boosted --replicas=0 2>/dev/null || true
oc -n "$DEMO" scale deployment/springboot-control --replicas=0 2>/dev/null || true
python3 tools/benchmark.py springboot-boosted 3
python3 tools/benchmark.py springboot-control 3
