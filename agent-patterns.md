# Agent engineering patterns
Use the linked runnable files as the full code context. Snippets are excerpts, not standalone programs.

| Pattern | Use when | Avoid when | Code / verification |
|---|---|---|---|
| Sequential | Order is known | Steps must branch | `g.add_edge("receive", "inspect")`; example 02 checks both events |
| Conditional | Decision is rule-based | Always same path | `add_conditional_edges("triage", router, ["track","other"])`; example 03 |
| Structured decision | Model selects a finite operation | A rule suffices | `Decision.model_validate(model.choose(s))`; denied-tool test |
| Tool schema | Inputs need validation | Calling unrestricted provider | `Lookup(order_id=..., customer_id=...)`; invalid ID test |
| Permission gate | Model proposes calls | Trusting model as security principal | check `selected not in allowed`; denied-tool test |
| Bounded loop | Multiple facts needed | One fixed read | `len(s["calls"]) >= MAX_CALLS`; example 05 |
| Repetition detection | Duplicate calls waste work | Calls intentionally repeat with distinct arguments | `selected in s["calls"]`; repeat test |
| State reduction | Events append | Field must replace | `Annotated[list[str], add]`; example 02 |
| Parallel reads | Independent work shares no writes | Shipping depends on order | Fan out distinct nodes with separate fields; test reducers before parallelizing |
| Persistent execution | Work survives interruption | Stateless quick response | `compile(checkpointer=saver)`; durable resume test |
| Thread isolation | Several sessions exist | Thread ID is treated as authorization | `config("alice")`; isolation test |
| Human approval | Consequential write | Low-risk deterministic read | `interrupt(proposal)`; example 07 |
| Resume | Reviewer has made a decision | Starting a new workflow | `Command(resume=decision)`; mismatch test |
| Retry | Transient read failure | Invalid schema or permission | `RetryPolicy(max_attempts=2, retry_on=TimeoutError)`; retry test |
| Idempotent effect | Operation can replay | Simply repeating an irreversible action | `INSERT OR IGNORE` scoped to order; dedup test |
| Subgraph | Reusable independent workflow | Extra agent without value | `parent.add_node("investigate", investigation.compile())`; example 09 |
| Supervisor | Work requires truly independent responsibilities | Simple routing already solves task | Route via constrained structured enum; no separate supervisor implemented |
| Evaluation | Behavior changes over time | A single anecdotal answer suffices | `assert result["calls"] == case["calls"]`; dataset test |
