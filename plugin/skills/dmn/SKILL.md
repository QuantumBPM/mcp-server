---
name: dmn
description: Model, write, review and test DMN 1.5 decision models for the QuantumBPM engine, proven with its validator and test runner. Covers decision requirement diagrams, decision tables and hit policies, item definitions, boxed expressions (context, invocation, relation, for, filter, conditional), business knowledge models, decision services and imports. Use it whenever someone creates or edits a .dmn file, turns business rules, a policy or a spreadsheet of conditions into decisions, asks which hit policy to use, debugs a decision that returns null or the wrong answer, or needs test cases for a decision model, even if they only say "rules" or "decision table".
---

# DMN modeling for QuantumBPM

QuantumBPM runs DMN 1.5 on its own engine. The goal of this skill is a model 
that deploys, returns the right answer, and comes with the tests that prove it. 
Write FEEL with the `feel` skill; call a decision from a process with the 
`bpmn` skill.

## The working loop

When the QuantumBPM MCP tools are available, use them at every step. They run
the same engine a deployment runs, so their answer is the production answer.

1. **Look before writing.** Call `dmn_examples` for any element you haven't
   written recently (`context`, `invocation`, `relation`, `for`, `filter`,
   `itemDefinition`, ...) and `dmn_examples` with `positions` for where each
   kind of logic may appear. The same models are in `references/examples/`.
2. **Validate after every edit.** `dmn_validate` (a `model` path, or inline
   `xml`) reports structure and its findings: a literal expression doing a
   boxed element's job, logic repeated across decisions, a missing hit policy,
   untyped variables, invocations bound to the wrong parameters. Fix findings,
   don't explain them away.
3. **Prove it with tests.** `dmn_test` runs cases and names the decision table
   rules no case reached. Cover every rule, both sides of every boundary, and
   the inputs that should match nothing. Use `path` to assert one field of a
   structured result. Save the suite next to the model with `save_as`, then
   rerun it with `cases_file` after each change.
4. **Debug with evidence.** `dmn_evaluate` with `verbose` shows every
   dependency's result and which rules matched.

Without the tools, still deliver the test table (inputs, expected output, the
rule it exercises) beside the model, and point the user to the QuantumBPM MCP
server (https://quantumbpm.com/docs/sdks/mcp-server) or the free devserver
(https://quantumbpm.com/docs/general/getting-started/local-development) to run
it. Say plainly that the model is untested.

Deliver: the `.dmn` file, its test suite, and a short summary of each decision
and its hit policy. Each edge case you describe (a missing input, a value out
of range, nothing matching) comes from a test of that case, or is marked as
untested: edge cases are where a confident guess is most often wrong.

## Structure first

Before any XML, write the requirements graph in plain text from the source
material:

```
Loan Offer        <- Eligibility, Risk Band, Rate Table (BKM)
Eligibility       <- Applicant
Risk Band         <- Applicant, Credit Score
```

- **One decision per business question.** "Is the applicant eligible", "which
  risk band", "what rate": three decisions, not one table with nine columns.
  Smaller decisions are testable one at a time and reusable.
- **Input data** are facts from outside: the applicant, the order, a score.
- **A business knowledge model (BKM)** holds logic used in more than one place,
  or logic complicated enough to deserve a name and parameters. Decisions
  invoke it.
- **A decision service** exposes a group of decisions as one callable unit with
  explicit inputs. Use it when a caller should see a few results and not the
  inner decisions.

## Writing the model

The skeleton the engine expects:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<definitions xmlns="https://www.omg.org/spec/DMN/20230324/MODEL/"
             id="loan_offer" name="Loan Offer"
             namespace="https://example.com/dmn/loan-offer">
  <itemDefinition id="tApplicant" name="tApplicant">
    <itemComponent id="tApplicant_age" name="age"><typeRef>number</typeRef></itemComponent>
  </itemDefinition>
  <inputData id="in_applicant" name="Applicant">
    <variable id="v_applicant" name="Applicant" typeRef="tApplicant"/>
  </inputData>
  <decision id="d_eligibility" name="Eligibility">
    <variable id="v_eligibility" name="Eligibility" typeRef="boolean"/>
    <informationRequirement id="ir_applicant">
      <requiredInput href="#in_applicant"/>
    </informationRequirement>
    <literalExpression id="le_eligibility"><text>Applicant.age &gt;= 18</text></literalExpression>
  </decision>
</definitions>
```

- **Names and ids.** `name` is what FEEL sees and may contain spaces
  (`Risk Band`). `id` is an XML id (no spaces) that `href="#..."` and the APIs
  use. A variable's name equals its element's name.
- **Every dependency is declared.** A decision reading another decision needs
  an `informationRequirement` with `requiredDecision`; reading input data,
  `requiredInput`; invoking a BKM, a `knowledgeRequirement`.
- **XML escaping.** In `<text>`, `<` is `&lt;` and `>` is `&gt;`. Strings keep
  their FEEL double quotes: `<text>"gold"</text>`.
- **Diagram.** The engine ignores DMNDI, and the QuantumBPM modeler lays out a
  model that has none, so you don't need to write it.

### Type everything

Give every structured value an `itemDefinition` with an `itemComponent` per
field, set `isCollection="true"` on lists, and put a `typeRef` on every
variable, input expression and output. Built-in types are `number`, `string`,
`boolean`, `date`, `time`, `date and time`, `days and time duration` and
`years and months duration`. Types are what make a date input arrive as a date
rather than a string, and what lets the validator catch a wrong field name.

`allowedValues` on a type, and `inputValues` on a table column, document a
domain, but the engine does not reject a value outside it: `"bronze"` passes
through a type allowing `"gold", "silver"`. When an invalid input must be
caught, make a decision that checks it.

### Choose the logic, in this order

| Need | Use |
|---|---|
| Output varies by rules over a few inputs | `decisionTable` |
| A structured result, or a calculation in named steps | `context` |
| Reuse logic with parameters | a BKM, called with `invocation` |
| Lookup data inside the model (a rate grid, a fee list) | `relation` |
| Transform, select or test a collection | `for`, `filter`, `some`, `every` |
| One branch | `conditional` |
| A short formula nothing above fits | `literalExpression`, last |

Boxed elements nest (`for` > `context` > `invocation`), and each one shows its
parts to the reader and to the validator, where one long FEEL string hides
them. Positions are restricted: a BKM's logic may only be a
`literalExpression`, `decisionTable`, `context` or `functionDefinition`, and a
decision table cell holds FEEL text, never a boxed element. The exact XML of
every element is in `references/expressions.md`.

## Decision tables

Read `references/decision-tables.md` for the full XML. The rules that matter:

- **Always set `hitPolicy`.** Without one the table is UNIQUE, and a UNIQUE
  table whose rules overlap fails only for the inputs in the overlap: rules
  `< 18`, `>= 18` and `>= 65` pass every test under 65 and fail at 70 with
  "UNIQUE hit policy violated: more than one rule matched".
- **Pick the policy for the business meaning.**
  - UNIQUE: the rules partition the input space; the default choice.
  - FIRST: ordered exceptions, where the order is the policy; say so in an
    annotation.
  - PRIORITY: several rules match, and the order of `<outputValues>` on the
    output column decides (not `allowedValues` on its type).
  - COLLECT with SUM, MIN, MAX or COUNT: fees, scores and counts that add up.
  - RULE ORDER or COLLECT: every matching output, as a list.
- **Partition ranges without gaps or overlap:** `< 18`, `[18..65)`, `>= 65`.
- **No empty cells.** Write `-` where a rule doesn't care; an empty input entry
  does not deploy.
- **Decide what no match means.** With no `defaultOutputEntry` the result is
  `null`, for every hit policy, including the list-returning ones and COUNT.
  Add a default, or an explicit rule, when "nothing matched" has a business
  answer.
- **Know what a null input does.** A missing input is `null`. Against `null`,
  `-`, `null` and `not(...)` match, comparisons and lists don't, and an
  interval or a function test such as `starts with(?, "X")` fails in strict
  mode. So a table fed nothing either quietly returns `null` or errors,
  depending on its entries. Every rule is checked, cell by cell from the left,
  stopping at the first cell that doesn't match, so a column that rules the case
  out (an `Eligible` column holding `true`) placed before the range keeps the
  range from ever seeing the null. Test the missing input on purpose.
- **Several outputs** make the result a context keyed by output name.

## Testing

A model is done when its suite passes and covers:

- every rule (the `dmn_test` report names the unreached ones),
- both sides of each boundary (17 and 18, 64 and 65),
- the input that should match nothing,
- a missing or null input, when callers can send one, evaluated through the
  decision callers call: a dependency that fails fails the whole call, even
  when the decision you tested on its own handled the null,
- each decision on its own, then the top decision end to end.

Write the expected value from the business rule, not from the model's current
output. A test that copies today's answer proves nothing.

## On QuantumBPM

- FEEL runs in strict mode: a runtime error stops the evaluation and names the
  decision, the line and the column, rather than becoming `null`.
- The evaluate API runs decisions and decision services by name; a deployed
  decision also keeps versions. A BPMN business rule task calls one by id.
- The console has a DMN modeler with import, a test panel and simulation.

## Common mistakes

- One giant decision table instead of a requirements graph.
- A missing `hitPolicy`, or FIRST used to paper over overlapping rules.
- A literal expression holding a whole if-else ladder or a nested context.
- Untyped inputs, so dates arrive as strings and field typos go unnoticed.
- Tests whose expected values were copied from the model's output.
- Logic copied into two decisions instead of a BKM both invoke.

## References

- `references/expressions.md`: XML for every expression element, item
  definitions, BKMs, invocations, decision services and imports, and where
  each element may appear.
- `references/decision-tables.md`: decision table XML, every hit policy's
  attribute value, unary tests, and a completeness checklist.
- `references/examples/`: complete, validated models for each kind of logic.
