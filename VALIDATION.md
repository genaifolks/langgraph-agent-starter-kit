# Validation · 31 December 2026

Clean Python 3.12 virtual environment. LangGraph 1.3.1 and SQLite checkpointer 3.1.1; transitive versions in requirements-lock.txt. Default deterministic model; no paid calls.

- pytest: 20 passed (including six evaluation dataset rows within one test).
- All ten numbered main.py examples executed successfully.
- python -m support_agent: tracking, interrupt and simulated approval succeeded.
- Tests exercise denied tools, invalid order IDs, cross-owner reads, rejection, mismatched approval, retry success/exhaustion, repeated calls, duplicate refund, in-memory isolation and durable restart/resume.
- Local API example demonstrates rejected unauthenticated demo request and approved synthetic request.
- No live provider credentials used; optional OpenAI integration not live-tested.
- No actual payments, real customer records, production authentication, load testing, distributed concurrency, network service timeouts or external deployments verified.
- SQLite ledger uniqueness is demonstration-level; real refunds need authenticated immutable authorization plus atomic idempotency at the payment/service boundary.
- Thread isolation tests establish separate checkpoints, not authorization security. API role headers are deliberately insecure and must be replaced before production.
- Editable installation from the repository succeeded; pytest rerun: 20 passed.
- Optional langchain-openai 1.8.11 dependency installed and imported successfully; pip check reported no broken requirements. See requirements-openai-lock.txt. Still no live-model execution.
- Brand review: prior prompt and context engineering covers and companion archives reviewed; authentic logo reused from the prior package. The website was accessed and its teal and neutral palette inspected; publication palette retains the established series colors.
- Publication: 35 A4 pages; all pages rendered, reviewed at page overview and selected detail size. Embedded Lato and monospace fonts; internal contents links and reference hyperlinks.
