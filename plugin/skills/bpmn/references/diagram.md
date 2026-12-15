# BPMNDI: placing shapes for the console modeler

The engine ignores BPMNDI. The QuantumBPM console modeler places shapes from it; without it every
shape stacks in the top-left corner until someone clicks Auto Layout. The example at the end passes
`bpmn_validate` and a dry run.

## Namespaces

Declare these on `<bpmn:definitions>` next to `bpmn` and `quantum`:

```xml
xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
```

## Structure

Put the diagram after the last `<bpmn:process>`, as the last child of `<bpmn:definitions>`:

```xml
<bpmndi:BPMNDiagram id="BPMNDiagram_1">
  <bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="review-request">
    <bpmndi:BPMNShape id="review_di" bpmnElement="review"><dc:Bounds x="200" y="120" width="100" height="80" /></bpmndi:BPMNShape>
    <bpmndi:BPMNEdge id="f_start_di" bpmnElement="f_start"><di:waypoint x="118" y="160" /><di:waypoint x="200" y="160" /></bpmndi:BPMNEdge>
  </bpmndi:BPMNPlane>
</bpmndi:BPMNDiagram>
```

- One `BPMNDiagram` with one `BPMNPlane`; the console reads only the first of each.
- The plane's `bpmnElement` is the process id. With pools, it is the `collaboration` id, and each
  `participant` gets a shape of its own with `isHorizontal="true"`.
- One `BPMNShape` per flow node, boundary event and pool, and one `BPMNEdge` per sequence flow.
  `bpmnElement` is the element's id. Name the DI ids `<id>_di`, as the console's exporter does.
- `dc:Bounds` is the top-left corner plus the size, in absolute coordinates. Shapes inside a
  sub-process are absolute too, not relative to the sub-process.
- A `bpmndi:BPMNLabel` with its own bounds is honoured only on events and gateways. Leave it out;
  the console places labels itself.

## Sizes

| Element | width x height | Note |
|---|---|---|
| start, end, intermediate and boundary event | 36 x 36 | |
| task of any kind, call activity, collapsed sub-process | 100 x 80 | also the console's default when a size is missing |
| gateway | 50 x 50 | |
| expanded sub-process, event sub-process, ad-hoc | about 350 x 200, or larger to fit its children | `isExpanded="true"` on the shape |
| pool (participant) | wide enough for its content plus about 40 on each side | `isHorizontal="true"` |

A sub-process shape is expanded by default in the console. `isExpanded="false"` collapses it to
100 x 80 and hides its children.

## Edges

`di:waypoint` points are absolute. The first point sits on the source's border, and the last on the
target's border. The console redraws both end points against the shapes, so only the bend points in
between change the picture. A straight edge needs just two points, and a right-angle bend needs one
extra point at the corner.

## Left-to-right layout recipe

1. Pick a centre line, for example `cy = 160`. Every main-path shape is centred on it, so
   `y = cy - height / 2`: events at 142, tasks at 120 and gateways at 135.
2. Give each step a column: x advances about 150 from one shape's left edge to the next, plus the
   width of a wider shape (start at x 82, task at 200, gateway at 375, task at 500...).
3. For a split, put the first branch on the centre line and each further branch a lane below (or
   above): add about 130 to `y` per lane (task at y 250 for `cy` 290). The join goes in the column
   after the widest branch, on the centre line.
4. Edges:
   - **Straight:** from the source's right middle `(x + w, cy)` to the target's left middle `(x, cy)`.
   - **Down from a split gateway:** from the gateway's bottom middle, then a corner at
     `(gateway centre x, branch cy)`, then right to the branch task's left middle.
   - **Back up into a join:** from the task's right middle to a corner at `(join centre x, branch
     cy)`, then up to the join's bottom middle.
5. A boundary event straddles the bottom edge of its host: `x = host.x + host.width - 48` (or any
   spot along the edge) and `y = host.y + host.height - 18`. Its path goes down: the next shape sits
   about 90 below the event, and the edge runs from the event's bottom middle straight down.
6. A sub-process body gets its own row inside the sub-process bounds: start event, tasks and end
   event centred on the sub-process's middle line, with about 30 of padding on the left.
7. Check that no two shapes overlap and that every flow node and flow has exactly one DI entry.

## Complete example

A user task with a 48-hour timer boundary, an exclusive gateway with a default flow, two service
tasks, an exclusive join and an end. It passes `bpmn_validate`. A dry run with `approved = false`
took `notify_no` and reached `done_end`.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
                  xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
                  xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
                  xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
                  xmlns:quantum="http://quantumbpm.com/schema/quantum/bpmn/1.0"
                  id="Definitions_review" targetNamespace="http://bpmn.io/schema/bpmn">
  <bpmn:process id="review-request" name="Review Request" isExecutable="true">
    <bpmn:startEvent id="start"><bpmn:outgoing>f_start</bpmn:outgoing></bpmn:startEvent>
    <bpmn:sequenceFlow id="f_start" sourceRef="start" targetRef="review" />
    <bpmn:userTask id="review" name="Review">
      <bpmn:extensionElements>
        <quantum:ioMapping>
          <quantum:input source="=request.amount" target="amount" />
          <quantum:output source="=approved" target="approved" />
        </quantum:ioMapping>
      </bpmn:extensionElements>
      <bpmn:incoming>f_start</bpmn:incoming>
      <bpmn:outgoing>f_reviewed</bpmn:outgoing>
    </bpmn:userTask>
    <bpmn:boundaryEvent id="review_timeout" name="48h" attachedToRef="review">
      <bpmn:outgoing>f_expired</bpmn:outgoing>
      <bpmn:timerEventDefinition><bpmn:timeDuration>PT48H</bpmn:timeDuration></bpmn:timerEventDefinition>
    </bpmn:boundaryEvent>
    <bpmn:sequenceFlow id="f_expired" sourceRef="review_timeout" targetRef="expired_end" />
    <bpmn:endEvent id="expired_end" name="Expired"><bpmn:incoming>f_expired</bpmn:incoming></bpmn:endEvent>
    <bpmn:sequenceFlow id="f_reviewed" sourceRef="review" targetRef="split" />
    <bpmn:exclusiveGateway id="split" name="Approved?" default="f_no">
      <bpmn:incoming>f_reviewed</bpmn:incoming>
      <bpmn:outgoing>f_yes</bpmn:outgoing>
      <bpmn:outgoing>f_no</bpmn:outgoing>
    </bpmn:exclusiveGateway>
    <bpmn:sequenceFlow id="f_yes" sourceRef="split" targetRef="notify_ok">
      <bpmn:conditionExpression>=approved = true</bpmn:conditionExpression>
    </bpmn:sequenceFlow>
    <bpmn:sequenceFlow id="f_no" sourceRef="split" targetRef="notify_no" />
    <bpmn:serviceTask id="notify_ok" name="Send Approval">
      <bpmn:extensionElements>
        <quantum:taskDefinition type="send-approval" />
        <quantum:ioMapping><quantum:input source="=request.id" target="requestId" /></quantum:ioMapping>
      </bpmn:extensionElements>
      <bpmn:incoming>f_yes</bpmn:incoming>
      <bpmn:outgoing>f_ok_done</bpmn:outgoing>
    </bpmn:serviceTask>
    <bpmn:serviceTask id="notify_no" name="Send Rejection">
      <bpmn:extensionElements>
        <quantum:taskDefinition type="send-rejection" />
        <quantum:ioMapping><quantum:input source="=request.id" target="requestId" /></quantum:ioMapping>
      </bpmn:extensionElements>
      <bpmn:incoming>f_no</bpmn:incoming>
      <bpmn:outgoing>f_no_done</bpmn:outgoing>
    </bpmn:serviceTask>
    <bpmn:sequenceFlow id="f_ok_done" sourceRef="notify_ok" targetRef="join" />
    <bpmn:sequenceFlow id="f_no_done" sourceRef="notify_no" targetRef="join" />
    <bpmn:exclusiveGateway id="join">
      <bpmn:incoming>f_ok_done</bpmn:incoming>
      <bpmn:incoming>f_no_done</bpmn:incoming>
      <bpmn:outgoing>f_end</bpmn:outgoing>
    </bpmn:exclusiveGateway>
    <bpmn:sequenceFlow id="f_end" sourceRef="join" targetRef="done_end" />
    <bpmn:endEvent id="done_end" name="Done"><bpmn:incoming>f_end</bpmn:incoming></bpmn:endEvent>
  </bpmn:process>

  <bpmndi:BPMNDiagram id="BPMNDiagram_1">
    <bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="review-request">
      <bpmndi:BPMNShape id="start_di" bpmnElement="start"><dc:Bounds x="82" y="142" width="36" height="36" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="review_di" bpmnElement="review"><dc:Bounds x="200" y="120" width="100" height="80" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="review_timeout_di" bpmnElement="review_timeout"><dc:Bounds x="252" y="182" width="36" height="36" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="expired_end_di" bpmnElement="expired_end"><dc:Bounds x="252" y="272" width="36" height="36" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="split_di" bpmnElement="split"><dc:Bounds x="375" y="135" width="50" height="50" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="notify_ok_di" bpmnElement="notify_ok"><dc:Bounds x="500" y="120" width="100" height="80" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="notify_no_di" bpmnElement="notify_no"><dc:Bounds x="500" y="250" width="100" height="80" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="join_di" bpmnElement="join"><dc:Bounds x="675" y="135" width="50" height="50" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="done_end_di" bpmnElement="done_end"><dc:Bounds x="832" y="142" width="36" height="36" /></bpmndi:BPMNShape>
      <bpmndi:BPMNEdge id="f_start_di" bpmnElement="f_start"><di:waypoint x="118" y="160" /><di:waypoint x="200" y="160" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="f_expired_di" bpmnElement="f_expired"><di:waypoint x="270" y="218" /><di:waypoint x="270" y="272" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="f_reviewed_di" bpmnElement="f_reviewed"><di:waypoint x="300" y="160" /><di:waypoint x="375" y="160" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="f_yes_di" bpmnElement="f_yes"><di:waypoint x="425" y="160" /><di:waypoint x="500" y="160" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="f_no_di" bpmnElement="f_no"><di:waypoint x="400" y="185" /><di:waypoint x="400" y="290" /><di:waypoint x="500" y="290" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="f_ok_done_di" bpmnElement="f_ok_done"><di:waypoint x="600" y="160" /><di:waypoint x="675" y="160" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="f_no_done_di" bpmnElement="f_no_done"><di:waypoint x="600" y="290" /><di:waypoint x="700" y="290" /><di:waypoint x="700" y="185" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="f_end_di" bpmnElement="f_end"><di:waypoint x="725" y="160" /><di:waypoint x="832" y="160" /></bpmndi:BPMNEdge>
    </bpmndi:BPMNPlane>
  </bpmndi:BPMNDiagram>
</bpmn:definitions>
```

For pools and an expanded sub-process, the same rules apply:

- The plane points at the collaboration: `<bpmndi:BPMNPlane bpmnElement="collab">`.
- The pool's shape is `<bpmndi:BPMNShape bpmnElement="pool_shop" isHorizontal="true">`, with bounds
  around everything.
- The sub-process shape is `isExpanded="true"` with bounds `x="200" y="80" width="350" height="200"`.
- The sub-process's start event, task and end event sit inside those bounds, in absolute
  coordinates, on its middle line (y 180).

That variant also passed `bpmn_validate` and a dry run.
