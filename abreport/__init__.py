"""abreport — config-driven warehouse A/B significance reports.

Point it at a JSON config (your table + metric names) and it renders the
BigQuery SQL for a user-level online A/B test (assignment -> rollup ->
two-proportion significance + guardrails). Run `python -m abreport demo`
to see the whole pipeline run end-to-end on synthetic data.
"""
__version__ = "0.2.0"
