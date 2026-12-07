UV = uv run

all: test

clean:
	rm -rf build dist
	find . -name '*.pyc' -exec rm \{\} \;

deps:
	uv pip install build twine

install:
	@# Install OpenFisca-Cote-d-Ivoire for development (editable).
	uv sync --extra dev --extra survey

build: clean deps
	@# Build and install the package from wheel to test the distributed version.
	uv build
	uv pip uninstall openfisca-cote-d-ivoire 2>/dev/null || true
	find dist -name "*.whl" -exec uv pip install {}[dev,survey] \;

check-syntax-errors:
	$(UV) python -m compileall -q .

format-style:
	$(UV) ruff format .

check-style:
	$(UV) ruff check .

test: clean check-syntax-errors check-style
	@# Launch tests from openfisca_cote_d_ivoire/tests directory (and not .) because TaxBenefitSystem must be initialized
	@# before parsing source files containing formulas.
	$(UV) pytest
	$(UV) openfisca test --country-package openfisca_cote_d_ivoire openfisca_cote_d_ivoire/tests/formulas
