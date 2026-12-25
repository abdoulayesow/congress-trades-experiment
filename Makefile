.PHONY: install doctor test archive-check docs-check

# There is no bare `python` or `pytest` on this box — both live in the venv.
PY ?= venv/bin/python

install:
	./setup.sh

doctor:
	$(PY) doctor.py

# Runs the suite and records what it actually reported into `system_state`, so
# the dashboard's test tile is generated rather than hand-maintained (it showed
# 426/426 for months because nothing ever wrote those keys). Exits with pytest's
# own return code, so a red suite still fails this target.
test:
	$(PY) -m scripts.record_test_counts

archive-check:
	deployment/archive_artifacts.sh --check

# Fails when a documented claim contradicts the repository: a `file:line`
# citation that no longer resolves, a dangling relative link, a new orphan
# document, or a `docs/README.md` that no longer matches its generator. Exit 7
# on divergence, matching archive-check; exit 5 if the check itself could not
# run. The project's recorded lesson is that a claim in a binding document is
# not evidence — this is the part that keeps checking.
docs-check:
	$(PY) -m scripts.check_doc_claims
