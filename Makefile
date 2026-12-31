# OPNsense branch or commit that the tests take the opnsense-dark theme from.
OPNSENSE_REF ?= stable/26.7
RUFF := ruff@0.14.0
THEME := src/opnsense/www/themes/opnsense-dark

.PHONY: help check lint test build upstream clean

help:
	@echo "make check   linters and tests"
	@echo "make build   builds the theme into out/"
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
	rm -rf upstream
	git init -q upstream
	git -C upstream sparse-checkout set $(THEME)
	git -C upstream fetch -q --depth 1 --filter=blob:none https://github.com/opnsense/core.git $(OPNSENSE_REF)
	git -C upstream -c remote.origin.url=https://github.com/opnsense/core.git -c remote.origin.promisor=true checkout -q FETCH_HEAD

test: upstream
	OPNSENSE_DARK=$(CURDIR)/upstream/$(THEME) python3 -B -m unittest discover -s tests -v

build: upstream
	rm -rf out
	python3 -B build_theme.py upstream/$(THEME) out/secotron

clean:
	rm -rf out upstream
