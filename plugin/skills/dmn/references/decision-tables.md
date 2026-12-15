# Decision tables

The exact XML of a `decisionTable` as the QuantumBPM engine runs it. Every snippet and result below
was checked with `dmn_validate` and `dmn_test`. Model elements and the other expressions:
`expressions.md`.

## Contents

[Full shape](#full-shape), [Hit policies](#hit-policies), [Compound outputs](#compound-outputs),
[No match](#no-match), [Unary tests](#unary-tests),
[Completeness and overlap checklist](#completeness-and-overlap-checklist)

## Full shape

```xml
<decision id="d_risk" name="Risk">
  <variable id="var_risk" name="Risk" typeRef="tRisk"/>
  <informationRequirement id="ir_risk_score"><requiredInput href="#in_score"/></informationRequirement>
  <informationRequirement id="ir_risk_channel"><requiredInput href="#in_channel"/></informationRequirement>
  <decisionTable id="dt_risk" hitPolicy="UNIQUE" outputLabel="Risk">
    <input id="i_score" label="Score">
      <inputExpression id="ie_score" typeRef="number"><text>score</text></inputExpression>
      <inputValues><text>[0..100]</text></inputValues>
    </input>
    <input id="i_channel" label="Channel">
      <inputExpression id="ie_channel" typeRef="string"><text>channel</text></inputExpression>
      <inputValues><text>"web","branch"</text></inputValues>
    </input>
    <output id="o_level" name="level" typeRef="string">
      <outputValues><text>"high","medium","low"</text></outputValues>
      <defaultOutputEntry id="doe_level"><text>"unknown"</text></defaultOutputEntry>
    </output>
    <output id="o_review" name="review" typeRef="boolean">
      <defaultOutputEntry id="doe_review"><text>true</text></defaultOutputEntry>
    </output>
    <annotation name="Reason"/>
    <rule id="r_high">
      <inputEntry id="r_high_score"><text>&lt; 50</text></inputEntry>
      <inputEntry id="r_high_channel"><text>-</text></inputEntry>
      <outputEntry id="r_high_level"><text>"high"</text></outputEntry>
      <outputEntry id="r_high_review"><text>true</text></outputEntry>
      <annotationEntry><text>low score</text></annotationEntry>
    </rule>
    <rule id="r_medium_web">
      <inputEntry id="r_mw_score"><text>[50..80)</text></inputEntry>
      <inputEntry id="r_mw_channel"><text>"web"</text></inputEntry>
      <outputEntry id="r_mw_level"><text>"medium"</text></outputEntry>
      <outputEntry id="r_mw_review"><text>true</text></outputEntry>
      <annotationEntry><text>no face to face check</text></annotationEntry>
    </rule>
    <rule id="r_medium_branch">
      <inputEntry id="r_mb_score"><text>[50..80)</text></inputEntry>
      <inputEntry id="r_mb_channel"><text>"branch"</text></inputEntry>
      <outputEntry id="r_mb_level"><text>"medium"</text></outputEntry>
      <outputEntry id="r_mb_review"><text>false</text></outputEntry>
      <annotationEntry><text>checked at the branch</text></annotationEntry>
    </rule>
    <rule id="r_low">
      <inputEntry id="r_low_score"><text>&gt;= 80</text></inputEntry>
      <inputEntry id="r_low_channel"><text>-</text></inputEntry>
      <outputEntry id="r_low_level"><text>"low"</text></outputEntry>
      <outputEntry id="r_low_review"><text>false</text></outputEntry>
      <annotationEntry><text>good score</text></annotationEntry>
    </rule>
  </decisionTable>
</decision>
```

- Child order: `input*`, `output+`, `annotation*`, `rule*`. In a rule: one `inputEntry` per input in
  input order, one `outputEntry` per output in output order, one `annotationEntry` per annotation.
- `inputExpression` is any FEEL over names in scope (`applicant.age`, `count(lines)`), with its
  `typeRef` as an attribute. `outputEntry` and `defaultOutputEntry` are full FEEL and may use the
  inputs (`amount * 0.05`). `label`, `outputLabel` and annotations are for readers; the engine ignores
  them.
- `inputValues` and `outputValues` are not enforced: `score = 150` matched `>= 80`. `outputValues`
  matters only as the order for PRIORITY and OUTPUT ORDER.
- A rule with fewer `inputEntry` elements than inputs treats the missing ones as `-`. Write them all.

## Hit policies

`hitPolicy` takes exactly these strings; `aggregation` goes with `COLLECT` only.

| `hitPolicy` | `aggregation` | Returns | Pick it when |
|---|---|---|---|
| `UNIQUE` | | the one matched rule; 2+ matches is an error | rules partition the inputs. Also the silent default when `hitPolicy` is left out |
| `ANY` | | the shared output; matches that disagree are an error | rules may overlap, but overlapping rules must agree |
| `PRIORITY` | | the matched output earliest in `outputValues` | several rules can fire and severity decides (decline over refer over accept) |
| `FIRST` | | the first matched rule in table order | ordered exceptions above a final `-` catch-all |
| `COLLECT` | | a list of every matched output, in rule order | all applicable items, such as every reason code |
| `COLLECT` | `SUM` | sum of the matched numbers | fees or points that add up |
| `COLLECT` | `MIN` | smallest matched number | the best rate among the matches |
| `COLLECT` | `MAX` | largest matched number | the worst score among the matches |
| `COLLECT` | `COUNT` | number of matched rules | how many flags fired |
| `RULE ORDER` | | a list of matched outputs in table order | a list where row order carries meaning |
| `OUTPUT ORDER` | | a list sorted by `outputValues` | every match, most important first |

PRIORITY needs `outputValues`, as OUTPUT ORDER does (`score = 20` returns `"decline"`, `45`
returns `"refer"`, `90` returns `"accept"`):

```xml
<decisionTable id="dt_priority" hitPolicy="PRIORITY">
  <input id="i_pr"><inputExpression id="ie_pr" typeRef="number"><text>score</text></inputExpression></input>
  <output id="o_pr" typeRef="string">
    <outputValues><text>"decline","refer","accept"</text></outputValues>
  </output>
  <rule id="r_pr_1"><inputEntry id="r_pr_1_in"><text>-</text></inputEntry><outputEntry id="r_pr_1_out"><text>"accept"</text></outputEntry></rule>
  <rule id="r_pr_2"><inputEntry id="r_pr_2_in"><text>&lt; 60</text></inputEntry><outputEntry id="r_pr_2_out"><text>"refer"</text></outputEntry></rule>
  <rule id="r_pr_3"><inputEntry id="r_pr_3_in"><text>&lt; 30</text></inputEntry><outputEntry id="r_pr_3_out"><text>"decline"</text></outputEntry></rule>
</decisionTable>
```

An aggregation is one more attribute on the same shape:
`<decisionTable id="dt_sum" hitPolicy="COLLECT" aggregation="SUM">`.

- Mistake: abbreviations or lower case. `hitPolicy="C+"` and `aggregation="sum"` fail at evaluation
  (`unsupported hit policy: C+`, `unsupported COLLECT aggregation: sum`); `dmn_validate` does not
  report them. Write `hitPolicy="COLLECT" aggregation="SUM"`.
- PRIORITY and OUTPUT ORDER read only the output's `<outputValues>`. The `allowedValues` of the
  output's typeRef are not used, and a PRIORITY table without `outputValues` returns the first
  matched rule.
- COLLECT without aggregation, RULE ORDER and OUTPUT ORDER return a list. Type the decision with an
  `isCollection` itemDefinition; a `string` variable fails with `expected string, but got list`.
- UNIQUE and ANY violations surface only at evaluation, for the inputs that cause them:
  `UNIQUE hit policy violated: more than one rule matched`,
  `ANY hit policy violated: matched rules have different outputs`.

## Compound outputs

Two or more `<output>` elements make the result a context keyed by each output's `name`:
`{"level": "high", "review": true}`. Name every output, and type the decision with an itemDefinition
whose components carry the same names (`tRisk` above has `level` and `review`). With `COLLECT`,
`RULE ORDER` or `OUTPUT ORDER` the result is a list of such contexts. One output needs no `name`; the
result is the bare value.

## No match

| Table | Result when no rule matches |
|---|---|
| every output has a `defaultOutputEntry` | the defaults: `{"level": "unknown", "review": true}` |
| some outputs have one | the defaults, null for the rest: `{"level": "unknown", "review": null}` |
| no `defaultOutputEntry`, any hit policy | `null`: also for a compound table (not a context of nulls), for `COLLECT` and `RULE ORDER` (not `[]`) and for `COUNT` (not `0`) |

## Unary tests

Input entries are unary tests against the column's value. The FEEL syntax page has the same table:
`docs_read` with `feel/syntax#unary-tests`.

| Entry | Matches |
|---|---|
| `-` | anything, null included |
| `"gold"`, `10` | equal to the value |
| `< 10`, `<= 1`, `> 10`, `>= 80` | the comparison |
| `[1..10]` | 1 to 10, both ends included |
| `(1..10)`, `]1..10[` | 1 to 10, both ends excluded |
| `[50..80)` | 50 included, 80 excluded |
| `1, 2, 3`, `"gold","silver"` | any of the listed values |
| `<= 1, >= 10` | either test: a comma is OR |
| `not(10)`, `not(1, 2)`, `not("gold")` | none of them |
| `null` | a null (missing) input |
| `>= date("2026-01-01")`, `[date("2025-01-01")..date("2025-12-31")]` | dates, with the same operators |
| `? > 5 and ? < 8`, `starts with(?, "PX")` | any boolean FEEL, `?` is the input value |

- Null inputs: `-`, `null` and `not(...)` match; comparisons, equality and lists do not; an interval
  or a function such as `starts with(?, "PX")` fails the evaluation in strict mode, the default
  (`cannot test null value in range`). Only FIRST stops at the first match, so put a `null` rule
  first in a FIRST table, or keep nulls out upstream.
- Mistake: an unquoted string. `gold` is a name, so every evaluation fails with
  `unknown identifier gold`, and `dmn_validate` does not report it. Write `"gold"`.
- Mistake: an empty cell. `<inputEntry><text></text></inputEntry>` does not deploy
  (`empty input entry, write - to match any value`). Write `-`.

## Completeness and overlap checklist

`dmn_validate` checks neither gaps nor overlaps, so the table is only as complete as its tests.

- [ ] `hitPolicy` is written, `aggregation` only with `COLLECT`, both in upper case.
- [ ] Each numeric column is covered end to end, and each boundary value belongs to exactly one rule:
      `< 50`, `[50..80)`, `>= 80`. `<= 50` next to `>= 50` overlaps at 50 and breaks UNIQUE.
- [ ] Each enumerated column lists every value or has a `-` / `not(...)` rule; an unlisted value
      (`"phone"` above) falls through to the default.
- [ ] No-match is decided: a final `-` rule in a FIRST table, `defaultOutputEntry`, or a documented null.
- [ ] Null inputs are decided: a `null` rule, or no interval test can see a null.
- [ ] Every cell is filled: `-` instead of empty, strings quoted, one entry per column.
- [ ] Compound outputs are all named and match the decision's itemDefinition.

`dmn_test` cases to write, then rerun after every edit (its report lists rules no case reached):

- one case per rule, with inputs that reach that rule only;
- each boundary and its neighbour (`49`, `50`, `79.9`, `80`);
- the no-match input, expecting the default or `null`;
- a missing input per column, expecting the null handling you chose;
- for ANY, PRIORITY, COLLECT and the ORDER policies, an input that fires several rules at once.

```json
[
  {"name": "rule r_high", "decision": "Risk", "inputs": {"score": 49, "channel": "web"}, "expect": {"level": "high", "review": true}},
  {"name": "boundary 50 web", "decision": "Risk", "inputs": {"score": 50, "channel": "web"}, "path": "level", "expect": "medium"},
  {"name": "boundary 80", "decision": "Risk", "inputs": {"score": 80, "channel": "web"}, "path": "level", "expect": "low"},
  {"name": "no match", "decision": "Risk", "inputs": {"score": 60, "channel": "phone"}, "expect": {"level": "unknown", "review": true}}
]
```
