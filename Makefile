PYTHON ?= python3

.PHONY: test test-docker test-host-unit smoke

test:
	./scripts/test-in-docker.sh

test-docker:
	./scripts/test-in-docker.sh

test-host-unit:
	PYTHONPATH=src $(PYTHON) -m unittest tests.test_model

smoke:
	./scripts/test-in-docker.sh
