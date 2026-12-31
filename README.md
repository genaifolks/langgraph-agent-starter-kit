# Building AI Agents with LangGraph

![GenAIFolks](assets/genaifolks-logo.png)

Engineering Playbook 03 · v1.0 · Less hype. More building.

Build a synthetic customer support agent that routes requests, selects bounded read-only tools, grounds responses in facts, and pauses before a simulated refund.

![Complete graph](diagrams/architecture.svg)

## Quick start
Python 3.11+ (validation used 3.12). From the repository root:
```sh
python -m venv .venv
source .venv/bin/activate # Windows: .venv\Scripts\activate
python -m pip install -r requirements-lock.txt
python -m pip install -e . --no-deps
python examples/01-first-graph/main.py
python -m support_agent
python -m pytest -q
```
The default model is deterministic and uses no paid API. Expected demo: a delayed order, a pending refund approval, and a local simulated refund.

To try real model selection, install `pip install -e '.[openai]'` and set `SUPPORT_MODEL=openai`, `OPENAI_MODEL` to a supported model identifier and `OPENAI_API_KEY` in the shell. This optional adapter is untested with a live provider. It can choose only a structured read-only action; the application validates it and produces final responses itself. Keep synthetic data only. Do not use live credentials with the demo API.

## Learn by running
Run each `python examples/<folder>/main.py` in order:
1. 01-first-graph — one node.
2. 02-state — explicit audit reducer.
3. 03-routing — deterministic branching.
4. 04-tool-calling — validated LangChain tool.
5. 05-agent-loop — bounded evidence retrieval.
6. 06-memory — reopen a SQLite checkpoint.
7. 07-human-approval — pause, reject, approve.
8. 08-error-handling — inject timeout and exhaust retries.
9. 09-multi-agent — compose an investigation subgraph.
10. 10-api-integration — exercise demo API and reject an unauthorized request.

Each folder has an exercise. The complete app is in src/support_agent; datasets/evaluation.jsonl holds behavior fixtures; tests cover business rules and orchestration. See templates and agent-patterns.md for reusable designs.

## API
`uvicorn support_agent.api:app --host 127.0.0.1 --port 8000` is a loopback-only example. Open /docs. A caller-supplied demo role header is NOT secure authentication. Customer identity is fixed to synthetic Alice. The process is single-instance, in-memory and does not support real customer data. Replace headers with authenticated identities and enforce tenancy and authorization before deploying.

## Resources
[GenAIFolks](https://genaifolks.com/) · [LangGraph documentation](https://docs.langchain.com/oss/python/langgraph/overview)

The companion PDF and editable manuscript are in this distribution. See VALIDATION.md for tested versions and boundaries.

## License
Educational content: CC BY 4.0 (LICENSE). Original example code: MIT (LICENSE-CODE). Branding excluded. Third-party dependencies have separate licenses.

For the tested optional dependency snapshot, install `requirements-openai-lock.txt` instead of `requirements-lock.txt`. The provider import was checked but no live API call was made.
