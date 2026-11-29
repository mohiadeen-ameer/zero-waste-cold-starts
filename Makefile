CLUSTER ?= coldstarts
NS ?= kube-startup-cpu-boost-system
DEMO_NS ?= demo

.PHONY: cluster images load deploy demo observe clean

## Create the local kind cluster with InPlacePodVerticalScaling enabled
cluster:
	kind create cluster --name $(CLUSTER) --config kind-config.yaml

## Build the controller and demo-app images
images:
	docker build -t startup-cpu-boost:local controller
	docker build -t demo-app:local app

## Load the images into the kind cluster
load:
	kind load docker-image startup-cpu-boost:local --name $(CLUSTER)
	kind load docker-image demo-app:local --name $(CLUSTER)

## Deploy CRD, RBAC, controller, TLS cert, and webhook
deploy:
	kubectl apply -f deploy/crd.yaml
	kubectl apply -f deploy/rbac.yaml
	kubectl apply -f deploy/controller.yaml
	bash deploy/cert-gen.sh
	kubectl apply -f deploy/webhook.yaml

## Deploy the boost policy and the boosted + control demo workloads
demo:
	kubectl create namespace $(DEMO_NS) --dry-run=client -o yaml | kubectl apply -f -
	kubectl apply -f deploy/demo/boost-policy.yaml
	kubectl apply -f deploy/demo/app-boosted.yaml
	kubectl apply -f deploy/demo/app-control.yaml

## Watch controller logs
observe:
	kubectl -n $(NS) logs -f deploy/startup-cpu-boost

clean:
	kind delete cluster --name $(CLUSTER)
