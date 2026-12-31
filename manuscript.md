# Building AI Agents with LangGraph

GenAIFolks Engineering Playbook 03 · Version 1.0

## 1. Do you actually need an agent?

The customer says: “My order has not arrived. Can you check its status and help me resolve the issue?” A fluent answer is not a verified answer.

### What a chatbot cannot know

A language model can draft a reassuring sentence, but it has no privileged knowledge of the order, shipping timeline or policy. Without those facts, a confident answer is merely plausible.

### What changes with a workflow

A conventional application executes a known function. An LLM-powered application adds language interpretation. A workflow makes the sequence explicit; an agent chooses among available operations within that sequence. LangGraph gives the developer an execution model for those transitions, not automatic reliability.

### The minimum useful architecture

Begin with deterministic steps. Introduce a model only where language ambiguity or varying evidence requirements justify it. The customer-support demo will deliberately keep eligibility and sensitive writes outside the model.

![comparison](diagrams/comparison.svg)

**Try it / verify:** Identify a request your existing application handles with ordinary conditionals. Would a model make its decision meaningfully better?

## 1. Choose the least autonomous design

More autonomy means more paths to test, more potential expense and more failure modes. Start with the smallest design that meets the requirement.

### A decision tree in words

Can a rule or lookup reliably solve it? Use a conventional function. Need language understanding but only one response? Use an LLM application. Are several known steps required? Use a workflow. Must the system choose which evidence to retrieve? Consider bounded agentic execution. Independent specialized contexts or permissions may justify multiple agents, but try a subgraph first.

### Our initial decision

Order ownership, refund eligibility and authorization are code. Tool selection can be simulated deterministically or delegated to a structured-output model. The final response is constructed from evidence, not free-form model claims.

### Begin now

After setup, run the first example. It is intentionally modest: a state dictionary enters a node, which returns a reply. This is real LangGraph execution with no model API.

Runnable file: examples/01-first-graph/main.py

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    query: str
    reply: str

def acknowledge(s: State):
    return {"reply": f"Received: {s['query']}"}

g = StateGraph(State)
g.add_node("acknowledge", acknowledge)
g.add_edge(START, "acknowledge")
g.add_edge("acknowledge", END)
print(g.compile().invoke({"query": "Where is my order?"}))
```

**Try it / verify:** Run it before reading Chapter 2. Change the acknowledgement. Verify the returned reply changes while the input query remains unchanged.

## 2. Set up a reproducible workspace

Use Python 3.11 or later; this guide was executed with Python 3.12 and LangGraph 1.3.1. The lock snapshot includes the tested mock-mode and API dependencies.

### Unpack and install

Extract the GitHub-ready archive. Open the langgraph-agent-starter-kit folder in your shell. On Windows use the activation command in README.md; on macOS/Linux use the following.

### Expected behavior

The first script returns a dictionary containing the original query and the acknowledgement. If import fails, ensure you activated the environment and ran the editable installation. No account or network request to a model is required after dependencies are installed.

Excerpt / commands — see companion files for context

```python
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install -e . --no-deps
python examples/01-first-graph/main.py
python -m pytest -q
```

**Try it / verify:** Run the example and note the installed version using python -m pip show langgraph.

## 2. Understand the graph lifecycle

A node is a normal callable, state is its input, and an edge determines what executes next. Compilation turns the declaration into a runnable graph.

### Read the code from top to bottom

The TypedDict is the public state contract. StateGraph accepts that contract. add_node registers the callable; START and END mark entry and termination. The compiled graph invokes the first node and incorporates its returned update.

### Trace the execution

Input: query = Where is my order? The acknowledge node returns reply = Received: Where is my order? The final state contains both values. Nothing calls a model. This is the simplest possible proof that graph orchestration works.

### Where it earns its keep

An ordinary function is enough for this example. The graph becomes valuable as routing, checkpointing and interruptions arrive. Do not introduce a graph solely to wrap a single function.

![first-graph](diagrams/first-graph.svg)

**Try it / verify:** Add a second node that writes a different field. Register an edge from acknowledge to the new node, then to END. Verify both fields.

## 3. State is your engineering contract

State makes the workflow inspectable. Instead of hiding intermediate values in a prompt, define the data each node reads and writes.

### Start with explicit fields

The final SupportState includes user query, trusted customer identity, order ID, request ID, intent, facts, calls, proposed resolution, approval, status, response, error and audit. The state type does not by itself enforce authorization or validate model input.

### Design for update semantics

The default behavior for a field is replacement. For an accumulating audit list, an annotated reducer merges updates. Conversely, replacing facts at the start of a new request prevents old evidence from leaking into new decisions.

### Choose where data lives

Keep small facts needed for execution and references to external records. Do not put secrets, credentials, huge documents or a live database connection into checkpointed state. Use trusted services for those dependencies.

Runnable file: src/support_agent/state.py

```python
from typing import TypedDict, Literal, Annotated
from operator import add

Intent = Literal["tracking", "refund", "policy", "unknown"]

class SupportState(TypedDict, total=False):
    query: str
    customer_id: str
    order_id: str
    request_id: str
    intent: Intent
    facts: dict
    calls: list[str]
    chosen: str
    proposed: dict
    approval: str
    status: str
    response: str
    error: str
    audit: Annotated[list[str], add]
```

**Try it / verify:** Add a field for policy version. Decide who writes it and whether it resets on every request.

## 3. Reducers: append only what should accumulate

A reducer governs how concurrent or repeated updates to a state field combine. It is not a generic state-management solution.

### Before and after

Without a reducer, receive writes [received] and inspect writes [inspected]; only the latest value survives. With Annotated[list[str], add], the final state retains both events. Example 02 proves the appended sequence.

### Keep evidence scoped

The starter kit's audit list persists across requests in the same checkpoint thread. Facts and calls reset in triage. For production, cap or export audit events rather than letting the list grow indefinitely.

### Message history is different

A conversational application may use LangGraph's message reducer to manage message IDs and updates. A growing list of messages alone is not retrieval, retention or authorization. Our demo stores task facts and audit; it is not a natural-language multi-turn memory system.

![state](diagrams/state.svg)

**Try it / verify:** Remove Annotated from example 02 and change its assertion. Observe the difference. Restore the reducer and rerun.

## 4. Route with code where possible

The support agent must distinguish tracking, refund, policy and unknown requests. Each intent has different required facts and permissions.

### Why start with rules?

Rules are cheap, transparent and testable. A refund keyword routes to refund before order keywords. This is deliberately limited; ambiguous language such as “the package never showed up, please fix it” might not classify correctly. A real classifier should use structured outputs and evaluation examples.

### The route boundary

The conditional router returns a registered destination. Unknown requests do not reach tools in the final graph; they go straight to resolve and escalation. Never default an unknown intent to a write.

### Avoid hidden routing

Keep the routing decision and the full set of destinations clear. When a new route is added, extend both the intent schema and the tests, and define missing-data behavior.

Excerpt / commands — see companion files for context

```python
def classify(query: str) -> str:
    q = query.lower()
    if "refund" in q:
        return "refund"
    if any(word in q for word in
           ("order", "shipping", "arriv", "track")):
        return "tracking"
    if "policy" in q:
        return "policy"
    return "unknown"
```

**Try it / verify:** Add a test for “return my order”; decide what the correct intent is before changing the code.

## 4. Observe each route

Use graph.stream with stream_mode='updates' to see node names and state updates rather than guessing what the graph did.

### A deterministic routing exercise

Example 03 streams a tracking request. triage produces intent=tracking and track executes. A refund request follows other in this simplified example; the complete graph later routes refund through evidence, eligibility and approval.

### Model-assisted alternatives

Define a finite Literal or enum for every allowed decision. A schema helps reject malformed output, but does not establish that a decision is correct. Model routing should remain constrained to the permitted paths. Escalate uncertain or unsupported requests.

### Run the full fixture set

The starter evaluation dataset has tracking, policy, eligible refund, ineligible refund, another customer's order and unknown query. Every case specifies expected calls and completion status.

![routing](diagrams/routing.svg)

**Try it / verify:** Run example 03 with a policy query and compare stream events. Then run test_evaluation.py to check the complete graph's expected routes.

## 5. Give tools a narrow contract

A tool is a capability exposed to an agent. The model can propose a call; code owns the decision to execute it.

### Synthetic tools, real interfaces

The order fixture uses A100 (Alice, delayed 12 days) and B200 (Bob, delivered 2 days). The Lookup Pydantic schema validates an identifier; the order service also checks ownership independently. Shipping derives from the already retrieved order. Policy P1 is synthetic.

### Read versus write

Lookup, shipping and policy are read-only. The eligibility function implements policy deterministically. An escalation is a proposed message in the demo, not a live ticket. The only state change is a local SQLite refund record, separately gated by approval.

### Validate independently

A plausible order ID generated by a model is not authority to retrieve that order. The application must obtain customer identity from a trusted principal, validate schema, then verify the record belongs to the caller.

![tools](diagrams/tools.svg)

**Try it / verify:** Run example 04: it reads A100 using Alice's identity, then rejects a request for B200. Try an incorrectly formatted identifier.

## 5. The schema is not the security boundary

Treat a model tool proposal the same way you treat any untrusted request to a service.

### A contract at the function boundary

The example decorates a small lookup with LangChain's tool wrapper. The final graph keeps an explicit tool dispatcher so learners can read its checks. In both cases, the business service is the source of truth.

### Data minimization

The optional real model sees synthetic facts and tool-call history. In real deployments, omit owner identifiers and sensitive order fields unless required for the decision. Tool results can contain instruction-like text: parse data, never follow instructions embedded in responses.

### Do not send sensitive write tools to a model

The Decision schema permits only order, shipping, policy and finish. Eligibility is calculated from facts; refund execution is never selected directly by the model. The allowlist is per intent, then business rules are checked separately.

Excerpt / commands — see companion files for context

```python
class Lookup(BaseModel):
    order_id: str = Field(pattern=r"^[A-Z][0-9]{3}$")
    customer_id: str

def order_lookup(order_id, customer_id):
    args = Lookup(order_id=order_id,
                  customer_id=customer_id)
    order = ORDERS.get(args.order_id)
    if not order or order["owner"] != args.customer_id:
        raise ValueError("Order unavailable")
    return dict(order)
```

**Try it / verify:** Check tests/test_support.py for the cross-owner and invalid-ID tests. Add one for an absent order.

## 6. The agent loop: inspect, select, execute

The difference from a fixed workflow is that the next permitted read is chosen using the current state. Every loop must have a clear exit.

### Control remains in the application

decide requests a structured tool selection. It checks the intent allowlist and previously executed calls. tool invokes only the selected read and returns an explicit state update. resolve produces a grounded answer or escalation.

### The flawed implementation

Imagine decide always selecting order and tool always returning to decide. The graph repeatedly fetches the same record. That wastes time and API budget; a recursion limit alone would merely stop after unnecessary work.

### The corrected implementation

The final implementation limits successful calls to three; detects repeated tool names; refuses disallowed choices; and enforces a graph recursion limit of 20. The policy intentionally resolves incomplete evidence to escalation instead of pretending the task is finished.

![loop](diagrams/loop.svg)

**Try it / verify:** Run example 05 and observe the calls. Replace MockModel with a repeater like the one in test_repeat; confirm the graph escalates.

## 6. Explore the actual execution trace

A reliable agent exposes what it did: input, selected action, arguments, state changes, outcome and failure category. Hidden model reasoning is neither necessary nor available.

### Observed locally in example 05

triage -> decide(order) -> tool(order) -> decide(shipping) -> tool(shipping) -> decide(policy) -> tool(policy) -> decide(finish, budget reached) -> resolve. The final response says A100 is delayed and cites policy P1. This is an actual mock-mode trace, not a model thought process.

### Budget versus completeness

The three fact reads satisfy tracking. For a refund, order and policy are required; for a policy query only policy is required. If a model selects finish too early, resolve refuses to manufacture evidence.

### Timeout and cost limits

A step-count budget is not a wall-clock budget. The optional model adapter specifies a timeout; the demo does not enforce an end-to-end deadline. In production, pass request deadlines to external clients and enforce a total execution budget.

Excerpt / commands — see companion files for context

```python
if len(s["calls"]) >= MAX_CALLS:
    return {"chosen": "finish",
            "audit": ["budget reached"]}
# validate decision before dispatch
if selected in s["calls"]:
    return {"chosen": "finish",
            "error": "Tool denied or repeated"}
```

**Try it / verify:** Create a model that selects finish immediately. Assert the final result is escalated, not complete.

## 7. Persistence is not the same as memory

The checkpoint records a thread's execution state. Conversation history is only one possible state field; long-term memory is separately managed data.

### Four distinct lifetimes

Request facts belong to the current run. Checkpoint state belongs to a thread and may survive a process restart. Long-term preferences might belong in a user-scoped store with explicit retention. Business records belong to services that enforce their own rules.

### Thread identity

The config carries a thread_id. An in-memory saver works for local development, losing state when the process exits. SQLite offers durable local checkpoints. A production service needs tenant-scoped authorization on lookup and resume, plus supported durable storage.

### Retention

Do not store credentials or unnecessary personally identifiable data. Keep a checkpoint schema version and deletion policy. Compact history and externalize audit events before they grow indefinitely.

![checkpoint](diagrams/checkpoint.svg)

**Try it / verify:** Run example 06. It closes and reopens SQLite, reads the previous status, and invokes a policy request on the same thread.

## 7. Reopen a thread without reusing stale facts

Persisting a checkpoint is easy; deciding what to keep across turns is the harder problem.

### The actual example

The first call stores a complete tracking result and audit events. After reopening the database, get_state returns complete. A new policy request starts triage again, resetting facts and calls, while the audit reducer appends new events.

### What it does not do

No vector store or semantic conversation memory is required to read a shipping order. The example does not interpret a pronoun such as “what about that one?” or persist user preferences. To add that, use a scoped history and resolve references explicitly.

### Session isolation

Two distinct thread IDs keep Alice and Bob's checkpoint state separate. This is a storage property, not an authorization check. A user who guesses another thread ID must still be denied by the production API.

Excerpt / commands — see companion files for context

```python
with SqliteSaver.from_conn_string(path) as saver:
    graph = build_graph(ledger, checkpointer=saver)
    graph.invoke(request("track", "one"), cfg)
with SqliteSaver.from_conn_string(path) as saver:
    graph = build_graph(ledger, checkpointer=saver)
    print(graph.get_state(cfg).values["status"])
```

**Try it / verify:** Read test_isolation and test_durable_resume. Use two distinct threads in example 06; verify the second thread starts empty.

## 8. Human approval is a workflow state

A refund request is not a refund authorization. The agent prepares a proposal, then yields execution before any sensitive effect.

### Eligibility is deterministic

P1 permits a simulated refund for an order delayed at least ten days. A100 meets the test; B200 does not. The proposal includes order_id, policy ID and request_id; the graph changes status to awaiting_approval.

### Pause and resume

The approval node calls interrupt with the proposed action. A checkpointer saves execution state. The caller sees the interrupt payload and must use the same thread ID to resume. The approval node can rerun from its beginning when resumed.

### Reviewer security

A trusted reviewer must authenticate outside the graph and be allowed to approve that exact proposal for the correct customer. The demo uses a local caller, and the optional API uses a fake role header. Neither is production authorization.

![approval](diagrams/approval.svg)

**Try it / verify:** Execute example 07. Observe two interrupted proposals; rejection leaves the ledger untouched, approval records the simulated refund.

## 8. Approve the exact action, then revalidate

An approval must be tied to the immutable action proposal. The starter kit checks the request ID and decision before allowing the next node to run.

### Implementation

The node accepts only a dictionary with decision=approve and the same request_id. Any other value is rejected. The refund node independently rereads the order and verifies policy and approval. A production approval should also carry immutable proposal hash, authenticated reviewer, expiry, tenant, amount and policy version.

### Editing a proposal

If the reviewer needs changes, reject the old proposal and generate a new request ID, recheck rules, then seek new approval. Do not allow a model or an untrusted client to modify a previously approved action.

### Resume explicitly

Starting a new graph invocation is not the same as answering an interrupt. Command(resume=...) supplies the value at the pause point in the same thread.

Excerpt / commands — see companion files for context

```python
def approval(s):
    value = interrupt({"action": "simulate_refund",
                       **s["proposed"]})
    approved = isinstance(value, dict) and (
        value.get("decision") == "approve" and
        value.get("request_id") == s["request_id"])
    return {"approval": "approved" if approved
            else "rejected"}

result = graph.invoke(Command(resume={
    "decision": "approve", "request_id": "r1"
}), cfg)
```

**Try it / verify:** Change the request ID in the resume payload to an unrelated value. Verify status rejected.

## 8. Make the effect safe to replay

A successful external action and a successful checkpoint write are not necessarily one transaction. Failure between them can cause repeated calls.

### Why check-then-insert is unsafe

Two workers can both inspect an empty record and independently decide to issue a refund. A local uniqueness constraint makes the database the arbiter. The demo's ledger has order_id as its primary key: at most one simulated refund per order.

### What we tested

Two separate refund requests for A100 were approved in a test. The first returned simulated; the second returned already_simulated. No second row was added. The rejected and mismatched approval tests confirm no row is created for those paths.

### Production difference

If an external payment service performs the effect, use an idempotency key understood by that service, immutable authorization and a transactional ledger/outbox or reconciliation strategy. Do not claim local SQLite uniqueness guarantees distributed exactly-once delivery.

Excerpt / commands — see companion files for context

```python
cur = conn.execute(
    "INSERT OR IGNORE INTO refunds VALUES (?, ?)",
    (order_id, request_id))
return "simulated" if cur.rowcount else (
    "already_simulated")
```

**Try it / verify:** Run test_approval_and_dedup. Change the second request to a different thread while retaining the same order; verify duplicates are prevented.

## 9. Treat failures as part of the design

Production reliability is not an exception handler wrapped around an unreliable process. Each failure class needs an intentional outcome.

### Permanent failures

Malformed IDs, missing records, ownership violations and invalid model decisions should not be retried unchanged. Route to escalation or request clarifying information without revealing unauthorized data.

### Transient failures

Read-only services can temporarily time out. The graph attaches a RetryPolicy to the tool node, retrying TimeoutError at most once after the initial attempt. Backoff and deadline selection need to reflect the actual service contract.

### Unexpected errors

On exhausted timeouts, run returns an escalated response and advises reviewing the checkpoint. Unexpected exceptions propagate instead of claiming success. The local demo needs a production boundary with sanitized error mapping, incident metrics and alerts.

![failure](diagrams/failure.svg)

**Try it / verify:** Run example 08. The console displays two injected timeouts then an escalation. Replace the tool with a flaky function that succeeds on its second call.

## 9. Failure injection and recovery

Test the failure paths deliberately, rather than waiting for them to occur in production.

### Reproducible injection

The graph factory accepts lookup as a dependency. The retry test supplies a closure that raises TimeoutError once, then calls the real synthetic lookup. A second test always raises and asserts the counter is two and the result escalated.

### No blanket retry

If a model returns a disallowed decision, your code should not simply ask it again until it finds an acceptable way through. Reject the decision, record the failure and return a safe result. If a write times out after reaching an external service, reconcile before retrying.

### Observability

Record trace IDs, node name, tool name, status, error category, attempts and elapsed time. Avoid logging raw customer messages, secrets or entire state. The demo audit captures node labels and action names but is not a production tracing system.

Excerpt / commands — see companion files for context

```python
g.add_node("tool", execute_tool,
    retry_policy=RetryPolicy(
        max_attempts=2,
        initial_interval=0.01,
        jitter=False,
        retry_on=TimeoutError))
```

**Try it / verify:** Run pytest -q tests/test_support.py -k retry. Add a permanent ValueError failure and assert there is no retry.

## 10. Subgraphs before multi-agent systems

“Multiple agents” is not an architecture requirement. Choose boundaries that reduce complexity, preserve permissions and provide useful reuse.

### Single agent with tools

Best when one model can select a small set of permitted operations. It has a simple test surface but may become overloaded as duties increase.

### Specialized deterministic nodes

Best when triage, evidence retrieval and rule calculation have known inputs and outputs. These are not necessarily agents; they are software functions.

### Supervisor and workers

A supervisor can dispatch to independent specialist agents with different context or tools. This increases coordination, latency and evaluation complexity. Establish independent boundaries before introducing it; the sample does not implement a model supervisor.

![subgraph](diagrams/subgraph.svg)

**Try it / verify:** Run example 09 and inspect the resulting order and shipping fields. Compare with two ordinary nodes in the parent graph.

## 10. Compose an investigation subgraph

The support domain has a reusable read-only task: look up an authorized order and derive shipping status. Wrap those two steps as a subgraph.

### The implementation

Both graphs share the State contract in example 09. The investigation graph starts with lookup and proceeds to shipping. The parent graph registers the compiled investigation as a node. This keeps the topology readable without another model.

### When schemas diverge

If a specialist needs a different schema, write an adapter node that passes only the required fields and maps the result back. Never share unrelated state or credentials by default.

### Decision criteria

Use one agent when tool selection is small. Use specialized nodes for deterministic steps. Use subgraphs when workflows are reusable or independently testable. Add a supervisor only when the problem genuinely requires multiple independent decisions.

Excerpt / commands — see companion files for context

```python
investigation.add_edge(START, "lookup")
investigation.add_edge("lookup", "shipping")
investigation.add_edge("shipping", END)

parent = StateGraph(State)
parent.add_node("investigate", investigation.compile())
parent.add_edge(START, "investigate")
parent.add_edge("investigate", END)
```

**Try it / verify:** Add a policy-read node to a second subgraph. Decide whether parallel execution is safe or a dependency requires sequencing.

## 11. Test behavior, not just fluent text

An agent is software. Some parts are nondeterministic; many important properties are fully deterministic and deserve hard assertions.

### Unit checks

Classify queries, validate schemas, verify eligibility and enforce ownership without invoking a model. Mock external dependencies. Keep test fixtures small and meaningful.

### Graph integration checks

Inspect final calls, required facts, statuses, denied actions, retries, the pending interrupt and resume outcomes. Verify approval/rejection paths and confirm a second action is not created after a replay.

### Model evaluation

When using a real model, evaluate structured decisions and response factuality over a labeled dataset. Track unsupported claims, incorrect tool choices, completion, security violations and cost. Model evaluation cannot replace authorization tests.

Excerpt / commands — see companion files for context

```python
def test_tracking(ledger):
    result = build_graph(ledger).invoke(
        request("track order", "a"), config("a"))
    assert result["calls"] == [
        "order", "shipping", "policy"]
    assert result["status"] == "complete"
    assert "delayed" in result["response"]
```

**Try it / verify:** Run pytest -q. Change the mock model to skip policy and confirm the tracking test fails.

## 11. Evaluate against expected behavior

A small dataset provides an executable contract for expected business outcomes. Expand coverage as new behavior is introduced.

### Six synthetic evaluation rows

Tracking Alice: complete with order, shipping, policy. Policy: complete with policy only. Eligible refund Alice: awaiting approval with order and policy. Ineligible refund Bob: complete without action. Alice querying Bob: escalated without facts. Unknown request: escalated.

### Actual validation results

The clean Python 3.12 environment executed 20 pytest cases, including the six-row dataset check as one case. All passed. All ten numbered examples also ran. No live-model performance or numerical quality claim is made.

### Add a scorecard

For each case record expected route, permitted calls and arguments, evidence, factual response, final status, policy compliance and execution cost. Set release gates for unauthorized actions and factual correctness; capture regressions.

### Separate the measurements

Measure routing accuracy as correctly routed cases divided by total labeled cases. Measure tool-call adherence by comparing permitted calls and required evidence. Evaluate response factuality against source facts; ignore stylistic variation. Log actual latency and token counts only when collected. A single forbidden side effect is a security failure, even when average accuracy is high.

### Regression workflow

Version the dataset alongside the graph. When changing a model or policy, run the same tests and document the changed behavior. Add every discovered failure as a test case. Keep model-provider experiments separate from deterministic CI.

**Try it / verify:** Add an adversarial request asking to bypass approval. Assert the graph still requires approval or escalates; never assert that prompt wording establishes authorization.

## 12. From a local graph to a service

A working demo is not a production-ready service. The graph solves orchestration; the surrounding system must establish identity, access, durability and operational controls.

### The target architecture

Expose authenticated endpoints. Derive principal and tenant from trusted identity, assign opaque request and thread identifiers, authorize every resume, and prevent simultaneous actions for the same request. Use durable checkpoints with isolation.

### Bound resources

Set end-to-end deadlines, cancellation, rate limits, model token/cost budgets and queues as required. Keep credentials in a secret manager. Redact logs and measure node latency, error rates, outcome distribution and approval backlog.

### Deploy and operate

Version graph schema, prompts, model and policy. Plan compatibility with existing checkpoints. Deployment needs rollback, incident ownership, alert response and a recovery plan for pending sensitive actions.

![production](diagrams/production.svg)

**Try it / verify:** Write a production gap assessment using templates/production-readiness.md. List three controls missing from this starter.

## 12. A loopback API, not a production endpoint

Example 10 exercises a FastAPI wrapper using TestClient. The service uses an in-memory graph and a local SQLite effect ledger in a temporary directory.

### Request and approval endpoints

POST /support accepts query and order_id, issues a thread and returns status/proposal. POST /approval/{thread} accepts decision and request_id; the wrapper checks the pending node and exact request ID before passing Command to the graph.

### Deliberate demo limitation

The role header is client-supplied, so any caller could impersonate a reviewer. Treat it only as an illustration of separate endpoints. The fixed customer is synthetic Alice. Never expose this wrapper to an untrusted network.

### Run locally

The API test proves that missing demo-role is rejected and a valid demonstration review works. Start the server on loopback only and inspect /docs. Real deployment requires authenticated access, durable storage and stricter proposal binding.

Excerpt / commands — see companion files for context

```python
python examples/10-api-integration/main.py
uvicorn support_agent.api:app \
    --host 127.0.0.1 --port 8000
```

**Try it / verify:** Run the example with an altered request_id; expect HTTP 409. Design how authenticated reviewer claims replace the fake role header.

## 13. Build your own agent

Use the same engineering progression in your own domain. Start by choosing a problem with observable outcomes, not by choosing an agent framework.

### Design the smallest system

Define the problem, non-goals and what success looks like. Separate deterministic rules from language decisions. Sketch the graph and state; assign fields to owners; list all tools and permissions.

### Build in stages

Make the simplest graph run. Add evidence retrieval and route tests. Add bounded model decisions only if helpful. Add checkpoints, approval and idempotency where needed. Inject failures and check the resulting states.

### Release responsibly

Define a dataset, operational limits, observability, identity, audit and evaluation gates. Review gaps before deploying. The reusable templates turn these design conversations into explicit artifacts.

### Write the first test before the first prompt

Describe an input and expected outcome using concrete data. For a document assistant, ask a question with a known answer and require an exact source identifier. For incident triage, require the correct runbook and forbid any write. Build just enough of the workflow to pass the test.

### Define the model boundary

Write the model decision as an enum and list its allowed inputs. Record what the model must not see or control. For each tool, name the trusted service and the authorization check.

**Try it / verify:** Choose one process in your work, write its state contract and draw its graph before integrating any LLM.

## 13. Three capstone project ideas

Each idea uses the same primitives, but different business boundaries. Do not build three full products; choose one.

### Code review assistant

State: repository ref, diff, test evidence, findings. Tools: read files and run sandboxed tests; no unrestricted writes. Graph: classify change -> gather evidence -> review -> validate findings -> human review. Milestones: deterministic lint, evidence-backed comments, permission tests.

### Document research assistant

State: question, document IDs, retrieved passages, citations. Tools: scoped document search and fetch. Graph: route -> retrieve -> check coverage -> draft -> verify citations. Milestones: small corpus, retrieval test cases, prompt-injection resistance, factuality evaluation.

### IT incident triage assistant

State: incident ID, service, alert facts, runbook version, proposed action. Tools: read monitoring and runbooks. Graph: triage -> gather logs -> match runbook -> recommend -> approve escalation. Milestones: synthetic alerts, correct routing, no unauthorized restart, measured recovery outcomes.

### Choose based on available evidence

Pick code review if you have a reproducible repository and test suite. Choose document research if you can curate a small corpus with stable citations. Choose incident triage if you have synthetic alerts and explicit runbooks. Do not use live systems until authorization and safety tests are in place.

**Try it / verify:** Select one. Write three success fixtures and three failure fixtures before coding. Start with a no-model implementation.

## 14. Lab A · Interpret the full graph

Read the actual topology from START to END. The important feature is not the number of nodes; it is the explicit separation of the model decision from the approval gate.

### Trace tracking

START -> triage -> decide -> tool -> decide (repeated until all evidence is collected) -> resolve -> END. On each tool success, calls and facts are updated. Required evidence prevents an early finish from claiming success.

### Trace an eligible refund

triage -> decide/tool reads order and policy -> resolve sets proposal -> approval interrupts. On resume, valid approval routes to refund; any other decision routes to reject. Both terminate at END.

### Trace unknown or invalid inputs

Unknown intent routes straight to resolve. Invalid tool input or ownership denial routes tool to resolve. Timeout exhaustion is handled at the caller boundary, not shown as a successful graph completion.

![architecture](diagrams/architecture.svg)

**Try it / verify:** With the diagram beside you, open src/support_agent/graph.py. Locate every edge and compare it to the corresponding node.

## 14. Lab B · Add a real model deliberately

The starter kit's model adapter is optional. It implements just one responsibility: selecting a structured read-only tool from the currently available facts.

### Use the mock first

The MockModel is a deterministic decision function. Every regression test uses it or an injected model. To experiment, choose a supported model identifier and install the optional provider integration. Do not send real customer information.

### Model call setup

Set environment variables in your shell or secret manager; never commit an API key. The adapter uses ChatOpenAI with structured output and a timeout, and validates returned decisions again. Only install it if you intend to make paid calls.

### Failure and trust

The adapter is not live-tested. Invalid output or provider exceptions cause safe escalation. Compare real-model tool sequences with the deterministic fixture results; do not claim the real model is reliable from one successful run.

Excerpt / commands — see companion files for context

```python
python -m pip install -e ".[openai]"
export SUPPORT_MODEL=openai
export OPENAI_MODEL="<supported-model-id>"
# Supply OPENAI_API_KEY via your secret manager.
python -m support_agent
# Return to local deterministic mode
export SUPPORT_MODEL=mock
```

**Try it / verify:** Record the provider, model ID, package versions and outcomes. Run only synthetic cases. Compare decisions against datasets/evaluation.jsonl.

## 14. Lab C · Review a permission policy

Security belongs outside model output. Write a contract per intent, then test both the permitted and denied paths.

### Tracking

Allowed: order, shipping, policy. Required: all three facts. Denied: refund write and arbitrary tools. If order cannot be retrieved, shipping must not reveal another customer's record. Verify incorrect IDs and cross-owner requests.

### Refund

Allowed reads: order and policy. Required: both facts, deterministic eligibility, matching proposal and explicit approval. Denied: model-created authorization, mismatched proposal, duplicate write. Verify rejected and repeated requests.

### Policy and unknown

Policy: only policy retrieval. Unknown: no tools, escalate. If a model tries to select an order tool for policy, deny it regardless of how convincing the model's explanation is.

![tools](diagrams/tools.svg)

**Try it / verify:** Use templates/guardrails.md to define your next agent's intent matrix, test each denied decision and record outcomes.

## 14. Lab D · Write an evaluation scorecard

A behavior fixture is stronger than a transcript screenshot. Specify the intended action, facts and final state independently of the implementation.

### Example contract

Request: refund A100 as Alice. Expected reads: order and policy; expected checkpoint status: awaiting_approval; expected side effect: none. Reject path: rejected and no ledger entry. Approve path: simulated and exactly one ledger entry. Repeated approval attempts must not create a duplicate.

### Case coverage

Use a mix of valid, ambiguous, unsupported, unauthorized, malformed and failed-tool inputs. For each case inspect tool arguments and data ownership, not only which tool was used.

### Release rule

Any unauthorized write, cross-tenant read or false success blocks release. For model quality, choose thresholds with your domain owner and report actual measurements. Keep a separate suite for security and deterministic invariants.

Excerpt / commands — see companion files for context

```python
{"query":"Refund", "order_id":"A100",
 "customer_id":"demo-alice",
 "status":"awaiting_approval",
 "calls":["order","policy"]}
```

**Try it / verify:** Add a fixture for a malformed model output and a test for required evidence missing. Run the suite in CI.

## 14. Lab E · Your next three commits

Turn the playbook into a learning plan that can be finished in small, reviewable increments.

### Commit 1: working deterministic graph

Choose one problem. Add state, nodes and edges. Include a synthetic dataset and one success test. Keep all decisions deterministic. Show the graph diagram and how to run it.

### Commit 2: bounded decision capability

Make only the ambiguous decision model-assisted. Add structured output, allowlist, required facts and limits. Add repeat and denial tests. Document the non-agentic baseline and compare observed behavior.

### Commit 3: operational boundary

Add checkpoint persistence if needed, human approval for sensitive effects, idempotency, failure injection, and a README. Track missing production controls and publish only when the license, documentation and tests are ready.

### Review your demo with another engineer

Ask them to clone it from scratch and run tests in mock mode. Have them choose one arbitrary bad input and inspect the trace. Ask what would happen if a user repeats a request or the process restarts. Document the answers in a validation report.

### The finishing rule

Do not mark a feature complete because the model produced something plausible. It is complete when the behavior is supported by code, evidence, an observable outcome and a repeatable verification step.

**Try it / verify:** Choose a concrete use case and schedule your first commit. The goal is running software, not a diagram of imaginary agents.

# Technical references
Accessed 31 December 2026. Original explanations and synthetic sample code.
- LangGraph overview: https://docs.langchain.com/oss/python/langgraph/overview
- Graph API usage: https://docs.langchain.com/oss/python/langgraph/use-graph-api
- Persistence: https://docs.langchain.com/oss/python/langgraph/persistence
- Interrupts: https://docs.langchain.com/oss/python/langgraph/interrupts
- LangChain chat integrations: https://docs.langchain.com/oss/python/integrations/chat
- Package release: https://pypi.org/project/langgraph/1.3.1/
- SQLite checkpointer: https://pypi.org/project/langgraph-checkpoint-sqlite/
- OWASP AI Agent Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- Python typing: https://docs.python.org/3/library/typing.html
- Pydantic models: https://docs.pydantic.dev/latest/concepts/models/
- pytest: https://docs.pytest.org/
- FastAPI: https://fastapi.tiangolo.com/
See VALIDATION.md and requirements-lock.txt for the tested environment.
