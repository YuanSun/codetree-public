.PHONY: up load watch lag down test

up:    ## cluster + Kafka + KEDA + consumer + ScaledObject (needs minikube, kubectl, helm)
	./scripts/01-start-cluster.sh
	./scripts/02-install-kafka.sh
	./scripts/03-install-keda.sh
	./scripts/04-deploy-app.sh

load:  ## produce 100,000 messages to build lag
	./scripts/06-produce-load.sh

watch:
	./scripts/05-watch.sh

lag:
	./scripts/check-lag.sh

down:
	. scripts/env.sh && minikube delete --profile "$$MINIKUBE_PROFILE"

test:  ## no cluster needed
	python -m pip install -q -r requirements-dev.txt
	python -m pytest -q
