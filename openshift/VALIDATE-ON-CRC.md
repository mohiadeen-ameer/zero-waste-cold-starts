# Validate on OpenShift Local (CRC)

This repo's benchmark was run on **kind** (upstream Kubernetes v1.34). This runbook lets you re-run it
on **OpenShift Local (CodeReady Containers / CRC)** so you can honestly say "validated on OpenShift."

**What you need:** a macOS/Linux machine (arm64 or amd64) with ~15 GB free disk, ~9 GB RAM, and a
**Red Hat pull secret** (free, from <https://console.redhat.com/openshift/create/local>). The pull
secret is a credential only you can generate, so this step cannot be automated for you.

## 1. Install the tools (one time)

```sh
brew install crc openshift-cli          # macOS
# or download from https://developers.redhat.com/products/openshift-local/overview
crc version
```

## 2. Download the bundle and start the cluster

```sh
crc setup                              # downloads the OpenShift bundle (~15 GB, one time)
crc start -p ~/pull-secret.txt -m 10240 -c 6
eval "$(crc oc-env)"
oc login -u kubeadmin -p "$(crc console --credentials | awk '/kubeadmin/{print $3}')" \
   https://api.crc.testing:6443
```

> Save your pull secret to `~/pull-secret.txt` first (from the console.redhat.com link above).

## 3. Enable In-Place Pod Vertical Scaling

The feature is **GA since Kubernetes 1.35** and **beta (default-on) since 1.33**. CRC ships a current
OpenShift release, so:

```sh
# Check whether the gate is already on:
oc get featuregate cluster -o yaml | grep -A5 InPlacePodVerticalScaling
```

If it is not enabled and your CRC is on a release where it is still Technology Preview, enable it for
lab use only (this makes the cluster **permanently non-upgradeable** — do not do this on production):

```sh
oc patch featuregate cluster --type merge -p \
  '{"spec":{"featureSet":"CustomNoUpgrade","customNoUpgrade":{"enabled":["InPlacePodVerticalScaling"]}}}'
```

Wait for the cluster to settle (`oc get clusteroperators` shows all `True`).

## 4. Build and push the images to the internal registry

On OpenShift there is no `kind load`; push the images to the built-in registry instead:

```sh
eval "$(crc oc-env)"
oc new-project demo

# expose the registry route (one time)
oc patch configs.imageregistry.operator.openshift.io/cluster --type merge \
   -p '{"spec":{"defaultRoute":true}}'
REG=default-route-openshift-image-registry.apps-crc.testing

docker login -u kubeadmin -p "$(oc whoami -t)" "$REG" --tls-verify=false
docker build -t springboot-demo:v1 springboot-demo
docker tag springboot-demo:v1 "$REG/demo/springboot-demo:v1"
docker push "$REG/demo/springboot-demo:v1" --tls-verify=false

docker build -t startup-cpu-boost:v4 controller
docker tag startup-cpu-boost:v4 "$REG/kube-startup-cpu-boost-system/startup-cpu-boost:v4"
# (create the controller namespace first, then push)
```

Then edit `deploy/controller.yaml` and `deploy/demo/springboot-*.yaml` to reference
`image-registry.openshift-image-registry.svc:5000/demo/springboot-demo:v1` (in-cluster pull).

## 5. Deploy and label the namespace

```sh
oc new-project demo
oc label namespace demo startup-cpu-boost=enabled --overwrite   # opt-in (required by the webhook)
oc new-project kube-startup-cpu-boost-system
oc label namespace kube-startup-cpu-boost-system startup-cpu-boost=enabled --overwrite

oc apply -f deploy/crd.yaml
oc apply -f deploy/rbac.yaml
oc apply -f deploy/controller.yaml
bash deploy/cert-gen.sh            # self-signed TLS (kind path)
oc apply -f deploy/webhook.yaml
```

> **OpenShift-native TLS (preferred):** instead of `cert-gen.sh`, let the Service CA Operator rotate
> the webhook cert for you — annotate the Service with
> `service.beta.openshift.io/serving-cert-secret-name: startup-cpu-boost-webhook-certs` and the
> MutatingWebhookConfiguration with `service.beta.openshift.io/inject-cabundle: "true"`.

## 6. Deploy the demo and benchmark

```sh
oc apply -f deploy/demo/boost-policy.yaml
oc apply -f deploy/demo/springboot-boosted.yaml
oc apply -f deploy/demo/springboot-control.yaml

python3 tools/benchmark.py springboot-boosted 3
python3 tools/benchmark.py springboot-control 3
```

The controller pod runs under the default `restricted-v2` SCC (no privileged access required); if the
webhook pod fails to start, check `oc describe pod` for SCC admission errors.

## OpenShift-specific notes

- **SCC:** no privileged/hostPath/hostNetwork needed; `restricted-v2` is sufficient.
- **TLS:** prefer the Service CA Operator (above) over self-signed certs in production.
- **Webhook scope:** the webhook is gated by the `startup-cpu-boost: enabled` namespace label, so
  `openshift-*` namespaces are never intercepted.
- **Feature gate:** the `CustomNoUpgrade` path is lab-only and blocks upgrades; on current releases the
  feature is on by default and no gate is needed.
