
Observed while building and testing workflows on the connected instance (`echo010-revenue-os.hf.space`) through the n8n MCP connector, November 29 - December 2, 2026. Every item below was reproduced, not assumed. The next agent authoring workflows on any n8n instance should verify each behavior before relying on it.

### Instance defects

**1. If node (v2.3) routes ALL items to the TRUE branch.** Reproduced twice on this instance: an If node with a condition that fails for some items still sends every item down the true output. Switch (v2) shows the same class of behavior. Workaround: never use If or Switch for item-level branching. Use Code nodes that set an `outcome` field per item, then Filter/rowExists/rowNotExists nodes reading that field.

**2. Workflow SDK `node.to(a, b)` silently drops the second target.** When chaining `.to()` with two arguments, only the first connection is created. No error is raised. Workaround: one `.add(parent).to(childChain)` call per branch; converge with Merge nodes.

**3. Merge node v3.2 (append mode) starves inputs beyond the first two.** A 5-input merge receiving from parallel branches can wait indefinitely on inputs 2-4 depending on execution order. Workaround: chain 2-input merges in a tree, or converge through sequential merge nodes.

**4. Data Table node v1.1 parameter shapes.** The `columns` parameter must be an object (`{mappingMode: 'defineBelow', value: {...}, matchingColumns: [], schema: []}`), not a JSON string. A JSON string fails with "Could not get parameter". `dataTableId` must use the resource-locator form `{__rl: true, mode: 'id', value: '<tableId>', cachedResultName: '...'}`. Mode `'name'` fails. Row filters use the simple shape `filters.conditions[{keyName, condition, keyValue}]`.

**5. Per-workflow MCP access toggle.** Workflows created or imported through the n8n UI have "Available in MCP" disabled by default. The MCP connector then fails with "Workflow is not available in MCP" for `get_workflow_details`. There is no API path to flip it; it must be enabled per workflow in the UI (Workflow > Settings).

**6. Code node sandbox limits.** No `crypto` module. Use a JS hash (FNV-1a) for idempotency keys and email hashes. No ambient filesystem or network access beyond n8n nodes.

### Authoring rules that held up in testing

1. Validate with `validate_workflow` before every `create_workflow_from_code` / `update_workflow` call.
2. No `new Date()` in SDK code outside jsCode strings; no comments in SDK code.
3. Form-trigger executions park in "waiting" state until the completion form is fetched; the resume URL renders the completion page.
4. n8n nodes do not execute on empty input: seed guard rows (for example a draft row with status `seed`) so downstream gate code always runs.
5. Test branch coverage explicitly: one valid new record, one duplicate, one invalid input, one suppressed, one in-run duplicate. A single happy-path test hid the merge starvation defect.

### Proven pattern: the mini-OS lead pipeline

A 22-node lead pipeline was built and tested green on this instance (7 scenarios) using: form trigger, Data Tables as store, Code-node branching on an `outcome` field, rowExists/rowNotExists fan-out, chained 2-input merges, an idempotency key of `email_hash:campaign:step`, and a human-approval status on all drafts (`pending_approval`, never auto-sent). It was deleted at the owner's request before this redesign; the pattern, not the code, is the asset.