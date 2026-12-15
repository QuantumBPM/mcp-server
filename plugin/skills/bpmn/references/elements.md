# BPMN element reference for QuantumBPM

Exact XML shapes the QuantumBPM engine runs. Every snippet was checked inside a complete process
with `bpmn_validate`, and the behaviour described next to it with `bpmn_dry_run`. `bpmn_examples`
returns runnable whole processes. Validate and dry run your own model after copying a snippet.

## Contents

- [Conventions](#conventions), [global definitions](#global-definitions)
- Events: [start](#start-events), [end](#end-events), [intermediate catch](#intermediate-catch-events),
  [intermediate throw and link](#intermediate-throw-and-link-events), [boundary](#boundary-events)
- Tasks: [service](#service-task), [user](#user-task), [script](#script-task),
  [business rule](#business-rule-task), [send, receive, manual and generic](#send-receive-manual-and-generic-tasks)
- [Gateways](#gateways). Structure: [embedded](#embedded-sub-process), [event](#event-sub-process) and
  [ad-hoc](#ad-hoc-sub-process) sub-process, [call activity](#call-activity),
  [loops](#multi-instance-and-standard-loop), [compensation](#compensation)
- [ioMapping and taskHeaders](#iomapping-and-taskheaders), [field table](#field-table),
  [timer values](#timer-values), [not supported](#not-supported), [migrating](#migrating-camunda-and-zeebe-extensions)

## Conventions

- `xmlns:quantum="http://quantumbpm.com/schema/quantum/bpmn/1.0"`. Elements match by local name,
  whatever the prefix.
- A `quantum:` extension goes in the `<bpmn:extensionElements>` of the element it configures: the
  task, the event, the `<bpmn:message>`, or the `<bpmn:multiInstanceLoopCharacteristics>`.
- The snippets leave out `<bpmn:incoming>` and `<bpmn:outgoing>`. The engine and the console both
  derive them from each `sequenceFlow`'s `sourceRef` and `targetRef`.
- `xsi:type="bpmn:tFormalExpression"` is optional. If you write it, declare `xmlns:xsi`: the
  engine accepts it undeclared, but stricter XML tools reject the file.
- In XML, write `>` as `&gt;` and `<` as `&lt;`, and a quote inside an attribute as `&quot;`.

## Global definitions

Direct children of `<bpmn:definitions>`, outside every process. Events reference them by `id`, and
the runtime matches on the name or code.

```xml
<bpmn:message id="msg_payment" name="paymentReceived">
  <bpmn:extensionElements>
    <quantum:subscription correlationKey="=orderId" />
    <quantum:ttl>PT1H</quantum:ttl>
  </bpmn:extensionElements>
</bpmn:message>
<bpmn:message id="msg_order_created" name="orderCreated" />
<bpmn:error id="err_declined" name="Declined" errorCode="DECLINED" />
<bpmn:error id="err_dynamic" name="Dynamic" errorCode="=failureCode" />
<bpmn:escalation id="esc_late" name="Late" escalationCode="LATE" />
<bpmn:signal id="sig_halt" name="halt">
  <bpmn:extensionElements><quantum:ttl>PT30M</quantum:ttl></bpmn:extensionElements>
</bpmn:signal>
```

- **Message roles.** A message used only by process-root start events needs no subscription. Any
  other use needs `quantum:subscription`. A message used both ways is a deploy error, so declare
  two.
- **correlationKey** is FEEL over the waiting instance's variables. A publisher sends the value it
  resolved to, not the expression's name: the REST API and SDKs take `"correlationKeys": "A-1"`,
  and a publish of `{"orderId": "A-1"}` stays buffered while the instance waits. Types must
  match (`123` never matches `"123"`). `=quantum.instanceId` correlates an instance with itself.
- **quantum:ttl** is how long an unclaimed publish stays buffered: an ISO or Go duration (`1h30m`),
  or an RFC 3339 timestamp. The default is 1 hour for messages and 24 hours for signals.
- **errorCode, escalationCode, signal name**: a literal, or FEEL with `=` evaluated at the throw.
  A catch must reference a fixed code, so an error boundary on `err_dynamic` is a deploy error. In
  a dry run, `failureCode = "DECLINED"` thrown through `err_dynamic` was caught by a boundary on
  `err_declined`.
- A duplicate signal name is a deploy error, while a duplicate message name only warns.
- Mistake: one `<bpmn:message>` shared by a root start event and a catch.

## Start events

```xml
<bpmn:startEvent id="start" />
<bpmn:startEvent id="on_order"><bpmn:messageEventDefinition messageRef="msg_order_created" /></bpmn:startEvent>
<bpmn:startEvent id="on_halt"><bpmn:signalEventDefinition signalRef="sig_halt" /></bpmn:startEvent>
<bpmn:startEvent id="daily">
  <bpmn:timerEventDefinition><bpmn:timeCycle>R/P1D</bpmn:timeCycle></bpmn:timerEventDefinition>
</bpmn:startEvent>
```

- **None:** started by the API. **Message, signal:** each publish or broadcast of the name starts
  an instance.
- **Timer:** `timeDate` fires once and `timeDuration` once after the deploy. `R/...` fires every
  interval, and `R3/...` three times.
- Root starts are registered at deploy, so their names and timer values must be literals (a root
  timer of `=delay` is a deploy error). Only the latest deployed version starts by message,
  signal or timer.
- Error, escalation and conditional starts belong in an [event sub-process](#event-sub-process). A
  conditional start at the root only warns, and it never fires.
- Mistake: a FEEL timer on a root start event.

## End events

```xml
<bpmn:endEvent id="done" />
<bpmn:endEvent id="kill"><bpmn:terminateEventDefinition /></bpmn:endEvent>
<bpmn:endEvent id="refuse"><bpmn:errorEventDefinition errorRef="err_declined" /></bpmn:endEvent>
<bpmn:endEvent id="halt_all"><bpmn:signalEventDefinition signalRef="sig_halt" /></bpmn:endEvent>
<bpmn:endEvent id="undo_all"><bpmn:compensateEventDefinition /></bpmn:endEvent>
<bpmn:endEvent id="report_late">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:output source="=&quot;carrier delay&quot;" target="lateReason" /></quantum:ioMapping>
  </bpmn:extensionElements>
  <bpmn:escalationEventDefinition escalationRef="esc_late" />
</bpmn:endEvent>
<bpmn:endEvent id="announce">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:input source="=orderId" target="orderId" /></quantum:ioMapping>
  </bpmn:extensionElements>
  <bpmn:messageEventDefinition messageRef="msg_done" />
</bpmn:endEvent>
<bpmn:endEvent id="notify">
  <bpmn:extensionElements><quantum:taskDefinition type="notifier" /></bpmn:extensionElements>
  <bpmn:messageEventDefinition />
</bpmn:endEvent>
```

- **Terminate** inside a sub-process cancels the sub-process's other tokens, and the sub-process
  completes and takes its outgoing flow. At the root it ends the instance.
- **Error** goes to the nearest matching error boundary or error event sub-process. Uncaught, it
  raises an incident.
- **Escalation** goes up the scope chain to an escalation boundary or event sub-process. It carries
  the end event's output mappings (the handler read `lateReason`).
- **Message and signal:** only the input mappings go on the wire, so with no inputs the payload is
  empty.
- **Worker mode** (`notify`): a `taskDefinition` with an empty `<bpmn:messageEventDefinition />`,
  and the worker publishes. `messageRef` together with `taskDefinition` is a deploy error.
- **Compensation** compensates the scope, waits for the handlers, then ends.
- Mistake: expecting a message or signal end event to send the process variables.

## Intermediate catch events

```xml
<bpmn:intermediateCatchEvent id="wait_10m">
  <bpmn:timerEventDefinition><bpmn:timeDuration>PT10M</bpmn:timeDuration></bpmn:timerEventDefinition>
</bpmn:intermediateCatchEvent>
<bpmn:intermediateCatchEvent id="wait_payment">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:output source="=amount" target="paidAmount" /></quantum:ioMapping>
  </bpmn:extensionElements>
  <bpmn:messageEventDefinition messageRef="msg_payment" />
</bpmn:intermediateCatchEvent>
<bpmn:intermediateCatchEvent id="wait_halt"><bpmn:signalEventDefinition signalRef="sig_halt" /></bpmn:intermediateCatchEvent>
<bpmn:intermediateCatchEvent id="wait_ready">
  <bpmn:conditionalEventDefinition><bpmn:condition>=ready = true</bpmn:condition></bpmn:conditionalEventDefinition>
</bpmn:intermediateCatchEvent>
```

- Each catch has exactly one event definition and one outgoing flow.
- **Message:** an output mapping keeps the payload out of the scope (the dry run set `paidAmount`
  but not `amount`). A message still buffered within its TTL fires the catch at once.
- **Timer:** a `timeCycle` here fires once, after the first interval.
- **Conditional:** passes at once if already true; otherwise it re-evaluates on every variable
  update.
- An escalation catch also validates, but use an escalation boundary or event sub-process.
- Mistake: a catch event where a timeout is needed. It cannot carry a boundary, so use a receive
  task with a timer boundary, or an event-based gateway.

## Intermediate throw and link events

```xml
<bpmn:intermediateThrowEvent id="milestone" name="Order Accepted" />
<bpmn:intermediateThrowEvent id="notify_paid">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:input source="=order.total" target="amount" /></quantum:ioMapping>
  </bpmn:extensionElements>
  <bpmn:messageEventDefinition messageRef="msg_payment" />
</bpmn:intermediateThrowEvent>
<bpmn:intermediateThrowEvent id="broadcast"><bpmn:signalEventDefinition signalRef="sig_halt" /></bpmn:intermediateThrowEvent>
<bpmn:intermediateThrowEvent id="raise_late"><bpmn:escalationEventDefinition escalationRef="esc_late" /></bpmn:intermediateThrowEvent>
<bpmn:intermediateThrowEvent id="undo"><bpmn:compensateEventDefinition activityRef="book" /></bpmn:intermediateThrowEvent>
<bpmn:intermediateThrowEvent id="jump"><bpmn:linkEventDefinition name="toEnd" /></bpmn:intermediateThrowEvent>
<bpmn:intermediateCatchEvent id="land"><bpmn:linkEventDefinition name="toEnd" /></bpmn:intermediateCatchEvent>
```

- **None** is a pass-through milestone.
- **Message** publishes the input mappings and moves on. Worker mode works as on end events.
- **Signal** broadcasts. **Escalation** notifies a handler, and the throwing path continues.
- **Compensation** with `activityRef` compensates that activity, and without it every completed
  activity in the scope. It waits for the handlers.
- **Link:** the throw has no outgoing flow and the catch no incoming flow; they pair by `name`.
- Mistake: a link throw with no catch of that name in the same scope (deploy error).

## Boundary events

Message, signal and conditional boundaries take the same definitions as the catch events above.

```xml
<bpmn:boundaryEvent id="deadline" attachedToRef="review">
  <bpmn:timerEventDefinition><bpmn:timeDuration>PT24H</bpmn:timeDuration></bpmn:timerEventDefinition>
</bpmn:boundaryEvent>
<bpmn:boundaryEvent id="remind" attachedToRef="review" cancelActivity="false">
  <bpmn:timerEventDefinition><bpmn:timeCycle>R3/PT1H</bpmn:timeCycle></bpmn:timerEventDefinition>
</bpmn:boundaryEvent>
<bpmn:boundaryEvent id="declined" attachedToRef="charge"><bpmn:errorEventDefinition errorRef="err_declined" /></bpmn:boundaryEvent>
<bpmn:boundaryEvent id="changed" attachedToRef="work" cancelActivity="false">
  <bpmn:messageEventDefinition messageRef="msg_change" />
</bpmn:boundaryEvent>
<bpmn:boundaryEvent id="late" attachedToRef="stage" cancelActivity="false">
  <bpmn:escalationEventDefinition escalationRef="esc_late" />
</bpmn:boundaryEvent>
<bpmn:sequenceFlow id="f_deadline" sourceRef="deadline" targetRef="escalated_end" />
```

| Trigger | cancelActivity | Behaviour |
|---|---|---|
| timer | `true` (default) or `false` | `timeDuration` and `timeDate` fire once. `timeCycle` needs `false` and fires up to n times |
| error | must be `true` | catches the code from the host or anything inside it; `errorCode` reaches the scope |
| message, signal | either | non-interrupting fires on every match |
| conditional | either | fires when the condition turns true, also when it is already true at activation |
| escalation | either | from a throw inside the host (a sub-process or called child) |
| compensation | leave it out | no outgoing flow, see [compensation](#compensation) |

- `attachedToRef` names an activity in the same scope. Every boundary except compensation needs an
  outgoing flow (deploy error). Interrupting cancels the host and only the boundary path continues.
- The trigger payload (message variables, `errorCode`) lands in the enclosing scope even when the
  boundary has an output mapping: a dry run put both `address` and the mapped `newAddress` in the
  root. Choose payload names that cannot clobber process variables.
- The `boundary-timer` example from `bpmn_examples` fires `remind` at 1h, 2h and 3h, and
  `deadline` cancels the review at 24h.
- Mistake: a reminder timer without `cancelActivity="false"`, which cancels the task.

## Service task

```xml
<bpmn:serviceTask id="charge" name="Charge Card">
  <bpmn:extensionElements>
    <quantum:taskDefinition type="charge-card" retries="3" />
    <quantum:taskHeaders><quantum:header key="currency" value="EUR" /></quantum:taskHeaders>
    <quantum:ioMapping>
      <quantum:input source="=order.total" target="amount" />
      <quantum:output source="=receipt.id" target="receiptId" />
    </quantum:ioMapping>
  </bpmn:extensionElements>
</bpmn:serviceTask>
```

- `type` is required (deploy error) and may be FEEL: the dry run evaluated `type="=workerType"`.
- `retries="3"` offers a failing job again up to 3 times, 10 s apart. Then it raises
  `WORKER_ERROR`: a boundary on that code catches it, and otherwise it becomes an incident.
- Mistake: no `retries` on a task whose worker can fail briefly.

## User task

```xml
<bpmn:userTask id="approve" name="Approve">
  <bpmn:extensionElements>
    <quantum:assignmentDefinition assignee="=order.ownerId" candidateGroups="finance,operations" />
    <quantum:taskSchedule dueDate="=now() + duration(&quot;P2D&quot;)" />
    <quantum:priorityDefinition priority="70" />
    <quantum:formDefinition formKey="approve-form" />
    <quantum:ioMapping>
      <quantum:input source="=order.total" target="amount" />
      <quantum:output source="=approved" target="approved" />
      <quantum:output source="=quantum.completedBy" target="approvedBy" />
    </quantum:ioMapping>
  </bpmn:extensionElements>
</bpmn:userTask>
```

- The engine reads `assignee`, `candidateGroups`, `candidateUsers` (comma separated), `dueDate`,
  `priority` (0 to 100; a literal outside that range is a deploy error), and `formKey` or `formId`.
- Output mappings read the completion variables and `quantum.completedBy` (null in a dry run).
- Mistake: `assignee="order.ownerId"` without `=` assigns a user literally named "order.ownerId".

## Script task

```xml
<bpmn:scriptTask id="totals" scriptFormat="feel">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:output source="=total" target="orderTotal" /></quantum:ioMapping>
  </bpmn:extensionElements>
  <bpmn:script>{ total: sum(order.items.price) }</bpmn:script>
</bpmn:scriptTask>
```

- The script is FEEL only, and the body takes no `=`. A context result arrives entry by entry
  (`total`). Any other value arrives as `result` (map `count(order.items)` with
  `source="=result"`). Another `scriptFormat`, or an empty body, is a deploy error.
- Mistake: reading `result` from a script that returns a context.

## Business rule task

```xml
<bpmn:businessRuleTask id="decide">
  <bpmn:extensionElements>
    <quantum:calledDecision decisionId="discountBand" resultVariable="decision" />
    <quantum:ioMapping>
      <quantum:input source="=order.total" target="total" />
      <quantum:output source="=decision.band" target="band" />
    </quantum:ioMapping>
  </bpmn:extensionElements>
</bpmn:businessRuleTask>
```

- `resultVariable` is required. The latest version runs unless `bindingType="version"` and
  `version="3"` pin one. `bindingType="versionTag"`, `bindingType="deployment"` or a
  `taskDefinition` is a deploy error.
- A dry run needs `decisions` (the `business-rule-task` example from `bpmn_examples` comes with
  its `.dmn`).
- Mistake: input targets that differ from the DMN input names, so the decision sees nulls.

## Send, receive, manual and generic tasks

```xml
<bpmn:sendTask id="publish_receipt" messageRef="msg_receipt">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:input source="=receiptId" target="receiptId" /></quantum:ioMapping>
  </bpmn:extensionElements>
</bpmn:sendTask>
<bpmn:sendTask id="email">
  <bpmn:extensionElements><quantum:taskDefinition type="send-email" /></bpmn:extensionElements>
</bpmn:sendTask>
<bpmn:receiveTask id="await_ack" messageRef="msg_ack">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:output source="=accepted" target="customerAccepted" /></quantum:ioMapping>
  </bpmn:extensionElements>
</bpmn:receiveTask>
<bpmn:manualTask id="sign" name="Sign Paper Copy" />
<bpmn:task id="checkpoint" name="Checkpoint" />
```

- **Send:** with `messageRef` the engine publishes the inputs; with `taskDefinition` it is a
  worker job. Mistake: setting both, which only warns, and `messageRef` is ignored.
- **Receive:** waits like a message catch but, being an activity, takes boundaries and loops.
  Mistake: a message with no `quantum:subscription` (deploy error).
- **Manual and generic task:** pass straight through. Their mappings run, but no job is created and
  nothing waits; a `taskDefinition` on either is ignored (the dry run found no job). Mistake: a
  manual task for work that should block. Use a user task.

## Gateways

```xml
<bpmn:exclusiveGateway id="route" default="f_auto" />
<bpmn:sequenceFlow id="f_review" sourceRef="route" targetRef="review">
  <bpmn:conditionExpression>=amount &gt; 1000</bpmn:conditionExpression>
</bpmn:sequenceFlow>
<bpmn:sequenceFlow id="f_auto" sourceRef="route" targetRef="merge" />
<bpmn:parallelGateway id="fork" />
<bpmn:inclusiveGateway id="channels" default="f_email" />
<bpmn:eventBasedGateway id="first" />
<bpmn:sequenceFlow id="f_paid" sourceRef="first" targetRef="paid" />
<bpmn:sequenceFlow id="f_7d" sourceRef="first" targetRef="expired" />
<bpmn:intermediateCatchEvent id="paid"><bpmn:messageEventDefinition messageRef="msg_paid" /></bpmn:intermediateCatchEvent>
<bpmn:intermediateCatchEvent id="expired">
  <bpmn:timerEventDefinition><bpmn:timeDuration>P7D</bpmn:timeDuration></bpmn:timerEventDefinition>
</bpmn:intermediateCatchEvent>
```

| Gateway | Split | Join | Mistake |
|---|---|---|---|
| exclusive | first true condition in document order, then `default`, else an incident | passes each token through | a non-default flow without a condition always wins |
| parallel | every flow; conditions are ignored with a warning | waits for one token per incoming flow | joining branches an exclusive split never started: waits forever |
| inclusive | every true condition, then `default`, else an incident | waits until no other token can reach it | a parallel join after an inclusive split |
| event-based | the first catch to fire wins, the others are dropped | not a join | a task after it (deploy error) |

- The `default` flow has no condition (deploy error). A gateway must split or merge: one in and one
  out is a deploy error.
- **Event-based:** two or more flows, each straight to a message, timer or signal catch; a
  conditional catch is a deploy error. The 7-day timer won when no message came, and the message
  won at 2 days.
- **Conditions on an activity's own outgoing flows:** every true one starts a branch (a script task
  with `x > 0` and `x > 10` both true took both). Use an exclusive gateway for one path.

## Embedded sub-process

```xml
<bpmn:subProcess id="pay">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:output source="=receiptId" target="receiptId" /></quantum:ioMapping>
  </bpmn:extensionElements>
  <bpmn:startEvent id="pay_start" />
  <bpmn:sequenceFlow id="p1" sourceRef="pay_start" targetRef="charge" />
  <bpmn:serviceTask id="charge">
    <bpmn:extensionElements><quantum:taskDefinition type="charge-card" /></bpmn:extensionElements>
  </bpmn:serviceTask>
  <bpmn:sequenceFlow id="p2" sourceRef="charge" targetRef="pay_end" />
  <bpmn:endEvent id="pay_end" />
</bpmn:subProcess>
```

- One none start event inside. The body reads the parent scope, but nothing written inside leaves
  except through the sub-process's own output mapping.
- Mistake: expecting inner results after a sub-process that has no output mapping.

## Event sub-process

```xml
<bpmn:subProcess id="on_address" triggeredByEvent="true">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:output source="=shippingAddress" target="shippingAddress" /></quantum:ioMapping>
  </bpmn:extensionElements>
  <bpmn:startEvent id="address_start" isInterrupting="false">
    <bpmn:extensionElements>
      <quantum:ioMapping><quantum:output source="=address" target="shippingAddress" /></quantum:ioMapping>
    </bpmn:extensionElements>
    <bpmn:messageEventDefinition messageRef="msg_change" />
  </bpmn:startEvent>
  <bpmn:sequenceFlow id="a1" sourceRef="address_start" targetRef="address_end" />
  <bpmn:endEvent id="address_end" />
</bpmn:subProcess>
```

- The start event takes one message, timer, signal, error, escalation or conditional definition,
  shaped as above. Each was verified, for example
  `<bpmn:errorEventDefinition errorRef="err_declined" />` and a non-interrupting `R2/PT1H`
  timer that fired twice.
- No sequence flows in or out (deploy error), no loop and no boundary.
- `isInterrupting` defaults to `true`, and an error start must be interrupting (deploy error).
- **Interrupting** cancels the enclosing scope's tokens. Inside a sub-process, the sub-process then
  completes and takes its outgoing flow; at the root, the instance completes after the handler.
- **Non-interrupting** runs beside the scope, once per matching message, signal or timer tick.
- The start event's output mapping reads the trigger payload.
- Mistake: values set in the handler vanish. Put an output mapping on the `triggeredByEvent`
  sub-process itself.

## Ad-hoc sub-process

```xml
<bpmn:adHocSubProcess id="case">
  <bpmn:extensionElements>
    <quantum:adHoc activeElementsCollection="=[&quot;collect&quot;]" />
  </bpmn:extensionElements>
  <bpmn:serviceTask id="collect">
    <bpmn:extensionElements><quantum:taskDefinition type="collect-docs" /></bpmn:extensionElements>
  </bpmn:serviceTask>
  <bpmn:userTask id="interview" />
  <bpmn:completionCondition>=documents != null and interviewed = true</bpmn:completionCondition>
</bpmn:adHocSubProcess>
```

- There is no start event. `activeElementsCollection` lists the ids to start; other children start
  through the API (the `trigger` action in a dry run).
- The body ends when `completionCondition` is true, which cancels whatever still runs.
  `ordering="Sequential"` is a deploy error.
- Mistake: no `completionCondition`.

## Call activity

```xml
<bpmn:callActivity id="kyc">
  <bpmn:extensionElements>
    <quantum:calledElement processId="kyc-check" propagateAllChildVariables="false" />
    <quantum:ioMapping>
      <quantum:input source="=customer.id" target="subjectId" />
      <quantum:output source="=verdict" target="kycVerdict" />
    </quantum:ioMapping>
  </bpmn:extensionElements>
</bpmn:callActivity>
```

- `processId` is the child process id as a literal (FEEL is a deploy error). The latest version runs
  unless `bindingType="version"` with `version` pins one.
- Inputs become the child's start variables, and outputs read its result. Unmapped child variables
  stay in the child. A dry run needs `mocks.calls`, keyed by process id.
- Mistake: a file name or an expression as `processId`.

## Multi-instance and standard loop

Use one loop marker per task, sub-process or call activity, never on an event sub-process.

```xml
<bpmn:multiInstanceLoopCharacteristics isSequential="false">
  <bpmn:extensionElements>
    <quantum:loopCharacteristics inputCollection="=applicants" inputElement="applicant" outputCollection="scores" outputElement="=score" />
  </bpmn:extensionElements>
</bpmn:multiInstanceLoopCharacteristics>
<bpmn:multiInstanceLoopCharacteristics isSequential="true">
  <bpmn:extensionElements>
    <quantum:loopCharacteristics outputCollection="quotes" outputElement="=quote" />
  </bpmn:extensionElements>
  <bpmn:loopCardinality>=3</bpmn:loopCardinality>
  <bpmn:completionCondition>=numberOfCompletedInstances &gt;= 2</bpmn:completionCondition>
</bpmn:multiInstanceLoopCharacteristics>
```

- Exactly one of `inputCollection` or `loopCardinality` (deploy error). A parallel loop with a
  literal cardinality above 1000 is a deploy error.
- `inputElement` and `loopCounter` (from 1) live in each instance. The activity's output mapping
  runs per instance, then `outputElement` reads that instance's scope.
- `outputCollection` is index-aligned with the input, and an instance that never completed leaves
  `null` (the second loop gave `[10, 12, null]`).
- `completionCondition` must be the `<bpmn:completionCondition>` child. As an attribute on
  `quantum:loopCharacteristics` it is silently ignored (all 3 instances ran).

```xml
<bpmn:scriptTask id="poll" scriptFormat="feel">
  <bpmn:extensionElements>
    <quantum:ioMapping><quantum:output source="=result" target="attempt" /></quantum:ioMapping>
  </bpmn:extensionElements>
  <bpmn:standardLoopCharacteristics loopMaximum="5">
    <bpmn:loopCondition>=attempt &lt; 3</bpmn:loopCondition>
  </bpmn:standardLoopCharacteristics>
  <bpmn:script>loopCounter</bpmn:script>
</bpmn:scriptTask>
```

- A standard loop repeats while `loopCondition` holds, at most `loopMaximum` times (required, deploy
  error without). `testBefore="true"` checks before the first pass. `poll` ran 3 times.
- Mistake: an `outputElement` that names the worker's raw field when the output mapping renamed it.

## Compensation

```xml
<bpmn:boundaryEvent id="book_comp" attachedToRef="book"><bpmn:compensateEventDefinition /></bpmn:boundaryEvent>
<bpmn:serviceTask id="cancel_booking" isForCompensation="true">
  <bpmn:extensionElements><quantum:taskDefinition type="cancel-hotel" /></bpmn:extensionElements>
</bpmn:serviceTask>
<bpmn:association id="book_assoc" sourceRef="book_comp" targetRef="cancel_booking" />
```

- The boundary has no `cancelActivity` and no outgoing flow. The handler is a task (a sub-process or
  call activity is a deploy error) with `isForCompensation="true"`, no sequence flows, and an
  association from the boundary.
- A compensation throw or end event triggers it and waits for the handlers. Only completed
  activities are compensated; the dry run ran `cancel_booking` once.
- Mistake: wiring the handler with a sequence flow instead of an association.

## ioMapping and taskHeaders

```xml
<quantum:ioMapping>
  <quantum:input source="=order.customerId" target="customerId" />
  <quantum:input source="=&quot;PENDING&quot;" target="status" />
  <quantum:output source="=if approved then &quot;APPROVED&quot; else &quot;REJECTED&quot;" target="decision" />
</quantum:ioMapping>
<quantum:taskHeaders><quantum:header key="template" value="order-confirmation" /></quantum:taskHeaders>
```

- **Inputs** are evaluated in the outer scope before the element runs; their targets are local.
- **Outputs** are evaluated after, over the scope, the inputs and the result, and written to the
  enclosing scope. `target` is a plain name.
- **No output mapping:** a task's or event's whole result merges into its scope, a sub-process
  passes nothing, and a call activity passes only with `propagateAllChildVariables="true"`.
- **Headers** are static strings for the worker, never FEEL and never merged into variables.

## Field table

The `bpmn_examples` `fields` table.

Expression only: always evaluated, and `=` is optional (write it anyway).

| Element | Attributes |
|---|---|
| `quantum:ioMapping` | input `source`, output `source` |
| `bpmn:sequenceFlow` | `conditionExpression` |
| `quantum:loopCharacteristics` | `inputCollection`, `outputElement` |
| `bpmn:multiInstanceLoopCharacteristics` | `loopCardinality`, `completionCondition` |
| `bpmn:standardLoopCharacteristics` | `loopMaximum`, `loopCondition` |
| `quantum:adHoc` | `activeElementsCollection` |
| conditional event definition | `condition` |
| `quantum:subscription` | `correlationKey` |

Literal or expression: `=` is required for FEEL. Without it, the value is used as written, nothing
warns, and `bpmn_validate` does not parse it.

| Element | Attributes |
|---|---|
| `quantum:taskDefinition` | `type`, `retries` |
| `quantum:assignmentDefinition` | `assignee`, `candidateGroups`, `candidateUsers` |
| `quantum:taskSchedule` | `dueDate` |
| `quantum:priorityDefinition` | `priority` |
| `bpmn:error` | `errorCode` |
| `bpmn:escalation` | `escalationCode` |
| `bpmn:signal` | `name` |

- A code or signal name that is an expression can only be thrown; a catch must reference a fixed one.
- **Script body:** FEEL without `=`, because `scriptFormat="feel"` says so.
- **Names, never FEEL:** `inputElement`, `outputCollection`, ioMapping `target`, `resultVariable`,
  `processId`, header `key` and `value`, and every `*Ref`.
- **Timers:** `timeDuration` and `timeDate` take a literal or FEEL, with or without `=` (the literal
  is tried first). `timeCycle` is always a literal.
- `bpmn_dry_run` is what catches a missing `=` on a literal-or-expression field.

## Timer values

| Field | Accepts | Verified examples |
|---|---|---|
| `timeDuration` | ISO 8601, Go duration, variable name, FEEL | `PT10M`, `90m`, `slaWindow`, `=duration(sla)` |
| `timeDate` | ISO 8601 date-time, variable name, FEEL | `=deadline`, `deadline`, `=date and time(deadline) + duration("P1D")` |
| `timeCycle` | repeating interval literal | `R3/PT1H` (3 times), `R/P1D` (forever) |

- How `timeCycle` behaves depends on where it is:
  - on a root start, it fires every interval;
  - on a non-interrupting boundary or event sub-process start, every tick, up to n;
  - on an interrupting boundary, it is a deploy error;
  - on an intermediate catch, it fires once.
- A literal that does not parse is a deploy error: `PT1Q` is "not an ISO 8601, calendar, or
  Go-format duration, and not a valid FEEL expression". A bare word is read as a variable.
- The dry run's virtual clock starts at 2000-01-01T00:00:00Z, so a `timeDate` in a later year lies
  beyond any horizon. Test with dates just after that, or with `timeDuration`.

## Not supported

| Element or attribute | What the engine does | Use instead |
|---|---|---|
| `complexGateway` | deploy error | exclusive or inclusive gateway |
| `transaction` | not parsed; flows to it fail with "target node not found" | sub-process and compensation |
| `cancelEventDefinition` | silently ignored, the end event is a none end | compensation |
| compensation start event or event sub-process | deploy error | compensation boundary and handler |
| `eventBasedGateway instantiate="true"` | deploy error | message or signal start event |
| `eventGatewayType="Parallel"` | accepted, runs as exclusive | parallel gateway, then catches |
| conditional catch after an event-based gateway | deploy error | message, timer or signal catch |
| `adHocSubProcess ordering="Sequential"` | deploy error | sequence flows inside the ad-hoc |
| `scriptFormat` or condition `language` other than FEEL | deploy error | FEEL, or a service task |
| `taskDefinition` on a business rule task | deploy error | service task |
| `bindingType="versionTag"` or `"deployment"` | deploy error | `bindingType="version"` with `version` |
| sub-process or call activity as compensation handler | deploy error | a task |
| `processId="=expr"` on a call activity | deploy error | a literal process id |
| non-interrupting error start or boundary | deploy error | interrupting |
| interrupting boundary with `timeCycle` | deploy error | `cancelActivity="false"` |
| gateway with one incoming and one outgoing flow | deploy error | remove it |
| conditional start event at the root | warning, never fires | conditional event sub-process |
| message flows, pools, lanes | ignored at runtime | message throw and catch with correlation |
| no `isExecutable="true"` | validates, reported "not executable" | `isExecutable="true"` |

## Migrating Camunda and Zeebe extensions

Elements match by local name, so a `zeebe:` extension that shares a local name with its `quantum:`
counterpart still parses: a model with `zeebe:taskDefinition` and `zeebe:ioMapping` ran in a dry run.
Rename them anyway. Camunda 7 and Flowable attributes are ignored silently: a service task with only
`camunda:topic` fails with "serviceTask must have a taskDefinition type".

| Camunda 8 (Zeebe) | Camunda 7 / Flowable | QuantumBPM |
|---|---|---|
| `zeebe:taskDefinition` | `camunda:type="external" camunda:topic` | `quantum:taskDefinition type retries` |
| `zeebe:ioMapping` | `camunda:inputOutput` | `quantum:ioMapping` |
| `zeebe:taskHeaders` | `camunda:properties` | `quantum:taskHeaders` |
| `zeebe:subscription` | correlation in API calls | `quantum:subscription correlationKey` |
| `zeebe:assignmentDefinition` | `camunda:assignee`, `camunda:candidateGroups` | `quantum:assignmentDefinition` |
| `zeebe:taskSchedule`, `zeebe:priorityDefinition` | `camunda:dueDate`, `camunda:priority` | `quantum:taskSchedule`, `quantum:priorityDefinition` |
| `zeebe:formDefinition` | `camunda:formKey` | `quantum:formDefinition formKey` |
| `zeebe:calledElement` (propagates all by default) | `camunda:in`, `camunda:out` | `quantum:calledElement` (propagates nothing by default) and ioMapping |
| `zeebe:calledDecision` | `camunda:decisionRef` | `quantum:calledDecision decisionId resultVariable` |
| `zeebe:loopCharacteristics` | `camunda:collection`, `camunda:elementVariable` | `quantum:loopCharacteristics` |
| `zeebe:script` (ignored: "scriptTask must specify a non-empty `<script>`") | JavaScript or Groovy | `scriptFormat="feel"` with a FEEL `<bpmn:script>` |
| listeners, `camunda:class`, `delegateExpression` | | none: move the logic into a worker |

Camunda 7 expressions become FEEL: `${amount > 100}` is `=amount > 100`.
