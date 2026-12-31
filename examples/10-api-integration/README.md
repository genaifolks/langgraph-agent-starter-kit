# Api Boundary

Run from the repo root after the README setup:

    python examples/10-api-integration/main.py

Expected: 403 for customerless approval; simulated for reviewer.

Exercise: Try an invalid proposal request ID; expect HTTP 409.

Verify by comparing the output with the expected behavior.
