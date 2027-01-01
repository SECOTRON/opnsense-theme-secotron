# OPNsense tag, branch or commit that the tests take the opnsense-dark theme from.
OPNSENSE_REF ?= $(shell cat .opnsense-version)
UPSTREAM := upstream
RUFF := ruff@0.14.0
THEME := src/opnsense/www/themes/opnsense-dark

.PHONY: help check lint test build visual vm upstream clean

help:
	@echo "make check   linters and tests"
	@echo "make build   builds the theme into out/"
	@echo "make visual  screenshots of the sample pages, in three browsers"
	@echo "make vm      installs the theme in a real OPNsense (needs QEMU) and opens its pages"
	@echo "make clean   removes out/ and upstream/"
	@echo "OPNSENSE_REF=master tests against another OPNsense version"

check: lint test

lint:
	sh -n install.sh
	shellcheck install.sh
	shellcheck -x scripts/ci/*.sh
	uvx $(RUFF) check .
	bash scripts/ci/check-commits_test.sh

# Always fetched again, so that a changed OPNSENSE_REF takes effect.
upstream:
	rm -rf $(UPSTREAM)
	git init -q $(UPSTREAM)
	git -C $(UPSTREAM) sparse-checkout set $(THEME)
	git -C $(UPSTREAM) fetch -q --depth 1 --filter=blob:none https://github.com/opnsense/core.git $(OPNSENSE_REF)
	git -C $(UPSTREAM) -c remote.origin.url=https://github.com/opnsense/core.git -c remote.origin.promisor=true checkout -q FETCH_HEAD

test: upstream
	OPNSENSE_DARK=$(abspath $(UPSTREAM))/$(THEME) python3 -B -m unittest discover -s tests -v

build: upstream
	rm -rf out
	python3 -B build_theme.py $(UPSTREAM)/$(THEME) out/secotron

# BEFORE=<theme> compares with another build of the theme.
BROWSERS ?= chromium firefox webkit
visual: build
	uv run --script tests/visual/visual.py out/secotron out/visual $(if $(BEFORE),--before $(BEFORE)) --browsers $(BROWSERS)

vm:
	uv run --script tests/vm/vm.py out/vm --browsers $(BROWSERS)

clean:
	rm -rf out upstream
