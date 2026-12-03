# Lab targets (up, down) arrive with Lab 0.

EXPORT ?= lab-plan-export.pdf

.PHONY: plan-pdf verify-plan-pdf

# Turn a fresh Docs export of the plan into docs/plan/lab-plan.pdf with clickable checkboxes:
#   make plan-pdf EXPORT=path/to/export.pdf
plan-pdf:
	python3 -I tools/pdf/checkboxes.py make $(EXPORT) docs/plan/lab-plan.pdf

# Click every checkbox in the committed plan; fails if any box cannot be ticked.
verify-plan-pdf:
	python3 -I tools/pdf/checkboxes.py verify docs/plan/lab-plan.pdf
