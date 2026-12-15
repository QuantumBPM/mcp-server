---
name: bpmn
description: Model, write, fix and verify executable BPMN 2.0 processes for the QuantumBPM engine and its quantum extensions, proven by validation and a dry run on a virtual clock. Use it whenever someone creates or edits a .bpmn file or a bpmn process; wires service tasks to workers, user tasks, timers, messages, signals, errors, gateways, sub-processes, multi-instance or call activities; connects a process to a DMN decision or decision service; or asks why an instance took the wrong path, got stuck or raised an incident.
---

# BPMN modeling for QuantumBPM

QuantumBPM executes BPMN 2.0 processes. Standard BPMN says what the flow is;
the `quantum:` extensions say how it runs: which worker takes a task, which
variables go in and out, how a message finds its instance. The goal of this
skill is a process that deploys, takes the path the business expects on every
scenario, and comes with the dry runs that show it. Write expressions with the
`feel` skill and decisions with the `dmn` skill.

## The working loop

When the QuantumBPM MCP tools are available, use them at every step. The dry
run is the real interpreter on a virtual clock, so the path it reports is the
path a deployment takes.

1. **Read the field table first.** `bpmn_examples` with `fields` lists every
   attribute the engine evaluates and whether it needs the leading `=`.
   `bpmn_examples` with an element name (`ioMapping`, `boundaryEvent`,
   `multiInstance`, `correlationKey`, ...) returns a verified model; the same
   models are in `references/examples/`.
2. **Validate after every edit.** `bpmn_validate` checks structure, references
   and FEEL syntax, which is what a deploy checks. A clean result does not mean
   the expressions resolve at runtime.
3. **Dry run every scenario.** `bpmn_dry_run` with `variables`, `mocks` for
   service tasks and call activities, `events` for people and messages
   (`complete`, `message`, `signal`, with `at` or `after`), and `expect`
   (`reaches`, `avoids`, `status`, `variables`, `instances`) to turn each run
   into a pass or fail. Run the happy path and each exception: the timer that
   fires because nobody acted, the worker that raises a BPMN error, the message
   that never comes, the gateway input that matches no condition. A process
   with a business rule task also needs `decisions` (the `.dmn` files).

Without the tools, still deliver the scenario table (start variables, what
happens, expected end and variables) beside the model, point the user to the
QuantumBPM MCP server (https://quantumbpm.com/docs/sdks/mcp-server) or the free
devserver (https://quantumbpm.com/docs/general/getting-started/local-development),
and say plainly that the process is unverified.

Deliver: the `.bpmn` file; the scenarios and their dry run results; and for
each service task type, the contract its worker must meet (the variables it
receives through the input mapping, what it returns, which BPMN errors it may
raise). Each edge case you describe (a missing or wrongly typed variable, a
worker that fails, a task nobody completes) comes from a dry run of that case,
or is marked as untested: edge cases are where a confident guess is most often
wrong.

## The skeleton

```xml
<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
                  xmlns:quantum="http://quantumbpm.com/schema/quantum/bpmn/1.0"
                  id="Definitions_order" targetNamespace="https://example.com/bpmn">
  <bpmn:process id="order-fulfilment" name="Order fulfilment" isExecutable="true">
    <bpmn:startEvent id="start"><bpmn:outgoing>f1</bpmn:outgoing></bpmn:startEvent>
    <bpmn:sequenceFlow id="f1" sourceRef="start" targetRef="charge" />
    <bpmn:serviceTask id="charge" name="Charge payment">
      <bpmn:extensionElements>
        <quantum:taskDefinition type="payment-charge" retries="3" />
        <quantum:ioMapping>
          <quantum:input source="=order.id" target="orderId" />
          <quantum:input source="=order.total" target="amount" />
          <quantum:output source="=transactionId" target="paymentId" />
        </quantum:ioMapping>
      </bpmn:extensionElements>
      <bpmn:incoming>f1</bpmn:incoming><bpmn:outgoing>f2</bpmn:outgoing>
    </bpmn:serviceTask>
    <bpmn:sequenceFlow id="f2" sourceRef="charge" targetRef="size" />
    <bpmn:exclusiveGateway id="size" name="Large order?" default="f_standard">
      <bpmn:incoming>f2</bpmn:incoming>
      <bpmn:outgoing>f_review</bpmn:outgoing><bpmn:outgoing>f_standard</bpmn:outgoing>
    </bpmn:exclusiveGateway>
    <bpmn:sequenceFlow id="f_review" sourceRef="size" targetRef="end_review">
      <bpmn:conditionExpression>=order.total &gt; 1000</bpmn:conditionExpression>
    </bpmn:sequenceFlow>
    <bpmn:sequenceFlow id="f_standard" sourceRef="size" targetRef="end_done" />
    <bpmn:endEvent id="end_review"><bpmn:incoming>f_review</bpmn:incoming></bpmn:endEvent>
    <bpmn:endEvent id="end_done"><bpmn:incoming>f_standard</bpmn:incoming></bpmn:endEvent>
  </bpmn:process>
</bpmn:definitions>
```

The `quantum` namespace URI must be exactly this one. Ids are unique within
the process, every flow's `sourceRef` and `targetRef` resolve in the same
scope, and `isExecutable="true"` is what lets the engine start it.

## The "=" rule

A FEEL expression in a BPMN attribute starts with `=`. Without it the value is
a literal:

| Attributes | Rule |
|---|---|
| `taskDefinition` type and retries; `assignmentDefinition` assignee, candidateGroups, candidateUsers; `taskSchedule` dueDate; `priorityDefinition` priority; `error` errorCode; `escalation` escalationCode; `signal` name | Literal unless it starts with `=`. `assignee="request.ownerId"` assigns the task to a user literally named "request.ownerId" |
| `ioMapping` source; `conditionExpression`; `loopCharacteristics` inputCollection and outputElement; `bpmn:completionCondition` (a child element; the engine ignores it as an attribute); `loopCardinality`; `loopCondition`; `loopMaximum`; conditional event `condition`; `subscription` correlationKey; `adHoc` activeElementsCollection | Always FEEL. Write the `=` anyway, for consistency |
| `timeDuration`, `timeDate` | An ISO literal (`PT10M`) or FEEL, either works |
| `timeCycle` | Literal only (`R3/PT1H`) |
| `scriptTask` script body | FEEL without `=`; `scriptFormat` marks it |

A string inside an expression keeps its FEEL quotes, escaped in XML:
`source="=&quot;PENDING&quot;"`. `source="=PENDING"` reads a variable named
PENDING. `bpmn_validate` can't see a missing `=` on a literal-or-expression
field; a dry run shows it, because the instance goes somewhere else.

## Data flow

Give every activity a `quantum:ioMapping`.

- **Inputs gate what the activity hands out.** A worker, user task or decision
  receives the input-mapped names and only those.
- **Outputs choose what the process keeps.** Without an output mapping the whole
  result merges into the scope the activity runs in, which for a top-level
  activity is the process root, for the life of the instance. An ioMapping with
  inputs only still merges everything. In the skeleton the worker returns
  `transactionId` and `fee`; only `paymentId` reaches the process.
- **Enrich, don't replace.** A worker that adds fields to a variable returns
  them under its own name, and the output mapping merges them in:
  `source="=context merge([details, order])" target="order"`. The later context
  wins, so the fields the process started with (`order.id`, `order.total`)
  survive whatever the worker sends. Mapping the worker's copy over `order`
  loses any field it leaves out.
- **Scopes nest.** Sub-processes, multi-instance bodies and boundary handlers
  have their own scope. A name resolves innermost first; writing inside never
  reaches out except through output mappings.
- **Parallel branches writing the same variable: last write wins.** Give each
  branch its own output names.
- **Stored dates are strings.** Every variable is JSON, so a date, time or
  duration comes back as an ISO string in the next element. Wrap it:
  `date(dueDate) + duration("P1M")`, `duration(elapsed) > duration(sla)`. Two
  stored strings compare as text, without an error.
- **Reserved names:** `loopCounter`, `numberOfInstances`,
  `numberOfActiveInstances`, `numberOfCompletedInstances`,
  `numberOfTerminatedInstances`, `errorCode` and `quantum` (read-only engine
  metadata such as `quantum.businessId`, and `quantum.completedBy` in a user
  task's output mapping).

## Tasks, failures and errors

- **Service task:** `quantum:taskDefinition type` is the job type an external
  worker subscribes to through a QuantumBPM SDK (Go, Java, JavaScript, Python).
  `quantum:taskHeaders` passes static strings to the worker.
- **A BPMN error is a business outcome.** The worker raises it with a code, an
  error boundary on the task catches that code and the process routes around
  it ("card declined").
- **A failure is technical.** The job is retried `retries` times, then raises
  `WORKER_ERROR`: a boundary for that code catches it, otherwise the instance
  stops with an incident until an operator retries. Model expected outcomes as
  BPMN errors, not failures.
- **Errors, escalations, messages and signals are declared at the
  `definitions` root** and referenced by id (`errorRef`, `messageRef`, ...). A
  catch event matches a fixed code. A dynamic code goes on its own definition,
  `<bpmn:error id="err_dyn" errorCode="=failureCode"/>`, and can only be
  thrown.
- **User task:** `quantum:assignmentDefinition` (assignee, candidateGroups,
  candidateUsers), `quantum:taskSchedule` dueDate, `quantum:priorityDefinition`.
  Use `=` for anything computed.
- **Business rule task:** `quantum:calledDecision` with the decision's id and a
  `resultVariable`, plus an output mapping that keeps the one field the process
  needs. Gateways then route on that field, so the rules stay in the decision
  where `dmn_test` covers them.

## Flow control

- **Exclusive gateway:** conditions on the outgoing flows, and a `default`
  flow. Conditions are checked in document order and the first true one wins,
  and a non-default flow without a condition is always taken. With no matching
  condition and no default, the instance stops with an incident at the
  gateway.
- **The default flow is for "every condition is false", not "a condition
  failed".** A condition or mapping that reads a variable nobody set raises an
  incident ("unknown identifier"), and so does a condition that comes out
  `null`, such as the skeleton's `=order.total > 1000` when the order has no
  total. Neither takes the default. When a variable may be missing, give the
  condition its fallback, `=get or else(order.total, 0) > 1000`, and dry run
  that path before describing it.
- **Parallel gateway:** splits into all branches; a join waits for every
  incoming branch.
- **Inclusive gateway:** takes every branch whose condition is true; its join
  waits for the branches that were taken.
- **Event-based gateway:** a race between catch events, such as a reply
  message against a deadline timer.
- **Boundary timer:** `cancelActivity="true"` (the default) interrupts the task
  at a deadline; `cancelActivity="false"` fires beside it, for a reminder. A
  cyclic boundary timer must be non-interrupting.
- **Messages reach one instance by correlation.** The message's
  `quantum:subscription correlationKey="=orderId"` is evaluated over the
  waiting instance's variables, and a publisher sends the value it resolved
  to (`"correlationKeys": "A-1"` in the REST API and SDKs), of the same type.
  A mismatch doesn't fail: the message is buffered (`quantum:ttl` bounds it)
  and the instance waits.
- **Signals broadcast** to every waiting subscriber, by name.
- **Call activity:** the child runs as its own instance. Keep
  `propagateAllChildVariables="false"` (the default) and map out what the parent
  needs.
- **Multi-instance:** `quantum:loopCharacteristics` with inputCollection and
  inputElement, outputCollection and outputElement. outputElement reads one
  instance's scope, so the activity's output mapping has to lift the worker's
  result into it first. `isSequential="true"` runs one at a time.

`references/elements.md` has the XML and the engine's rules for every
supported element, and lists what the engine does not support.

## The diagram

The engine ignores BPMNDI. The QuantumBPM console modeler places shapes from
it, and a model without it imports with every shape stacked in the top-left
corner until someone clicks Auto Layout. When a person will open the model,
add BPMNDI with the recipe in `references/diagram.md`. Otherwise tell the user
to use Auto Layout after Import XML.

## Coming from Camunda or Flowable

Standard BPMN parses unchanged, and prefixes resolve by local name. Runtime
extensions don't carry over: map each `zeebe:`, `camunda:` or `flowable:`
extension to its `quantum:` counterpart in `references/elements.md`, add the
`=` where a value is an expression, and validate and dry run the result. Say
which extensions had no counterpart.

## Common mistakes

- A missing `=`, so an assignee, retry count or error code is a literal.
- No output mapping, so every worker result piles up in the root scope.
- An exclusive gateway without a default flow.
- Comparing stored dates or durations without converting them.
- A technical failure where a BPMN error was meant, or the other way round.
- Correlating a message by instance id, or publishing the key's name with
  its value (`{"orderId": "A-1"}`) instead of the value.
- An interrupting timer where a reminder was meant.
- Rules spread across gateway conditions instead of a decision.

## References

- `references/elements.md`: XML and engine rules for every supported element,
  the global definitions, the full field table, and what is not supported.
- `references/diagram.md`: BPMNDI shapes, edges and a left-to-right layout
  recipe, with a complete example.
- `references/examples/`: verified processes (io mapping, boundary timer,
  boundary error, message correlation, business rule task with its DMN, multi
  instance, call activity, user task).
