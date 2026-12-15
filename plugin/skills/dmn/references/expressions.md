# DMN XML reference: model elements and expressions

Exact XML shapes the QuantumBPM engine runs. Every snippet was checked inside a complete model with
`dmn_validate` and evaluated with `dmn_test`. `dmn_examples` returns runnable whole models. Decision
tables have their own file: `decision-tables.md`.

## Contents

- Model elements: [definitions](#definitions), [itemDefinition](#itemdefinition),
  [inputData](#inputdata), [decision and informationRequirement](#decision-and-informationrequirement),
  [businessKnowledgeModel and knowledgeRequirement](#businessknowledgemodel-and-knowledgerequirement),
  [decisionService](#decisionservice), [import](#import)
- [Positions: which expression may appear where](#positions)
- Expressions: [literalExpression](#literalexpression), [decisionTable](#decisiontable),
  [context](#context), [invocation](#invocation), [relation](#relation), [list](#list),
  [functionDefinition](#functiondefinition), [conditional](#conditional), [for](#for),
  [some and every](#some-and-every), [filter](#filter)

Common rules: every element gets a unique `id`. FEEL goes in a `<text>` child. `typeRef` is an
attribute everywhere except on `itemDefinition` and `itemComponent`, where it is a child element.

## definitions

```xml
<?xml version="1.0" encoding="UTF-8"?>
<definitions xmlns="https://www.omg.org/spec/DMN/20230324/MODEL/"
             id="order_rules"
             name="Order Rules"
             namespace="https://example.com/dmn/order-rules">
  <!-- import*, itemDefinition*, then inputData, decision, businessKnowledgeModel, decisionService -->
</definitions>
```

- `xmlns` is the DMN 1.5 MODEL namespace. The engine matches elements by local name and does not
  check the namespace, so no other namespace is required (a file with the DMN 1.3 `20191111`
  namespace, or none, parses the same). Add `dmndi`, `dc` and `di` only for diagram shapes.
- `id` is the `definitionsID` the evaluate API addresses; a deploy refuses a model without it.
  `namespace` is what an `import` of this model names.
- DRG elements may come in any order. Keep `import` and `itemDefinition` first, as the schema does.
- Mistake: a raw `<` or `&` inside `<text>` is an XML syntax error (`expected element name after <`).
  Write `&lt;`, `&gt;`, `&amp;`, or wrap the FEEL in CDATA:

```xml
<literalExpression id="le_small"><text><![CDATA[total < 100 and total >= 0]]></text></literalExpression>
```

## itemDefinition

```xml
<itemDefinition id="tLine" name="tLine">
  <itemComponent id="tLine_sku" name="sku"><typeRef>string</typeRef></itemComponent>
  <itemComponent id="tLine_price" name="price"><typeRef>number</typeRef></itemComponent>
  <itemComponent id="tLine_qty" name="qty"><typeRef>number</typeRef></itemComponent>
</itemDefinition>
<itemDefinition id="tLines" name="tLines" isCollection="true">
  <typeRef>tLine</typeRef>
</itemDefinition>
<itemDefinition id="tTier" name="tTier">
  <typeRef>string</typeRef>
  <allowedValues><text>"gold","silver","bronze"</text></allowedValues>
</itemDefinition>
<itemDefinition id="tCustomer" name="tCustomer">
  <itemComponent id="tCustomer_tier" name="tier"><typeRef>tTier</typeRef></itemComponent>
  <itemComponent id="tCustomer_address" name="address">
    <itemComponent id="tCustomer_address_city" name="city"><typeRef>string</typeRef></itemComponent>
    <itemComponent id="tCustomer_address_country" name="country"><typeRef>string</typeRef></itemComponent>
  </itemComponent>
</itemDefinition>
```

- Built-in typeRefs: `number`, `string`, `boolean`, `date`, `time`, `date and time`,
  `days and time duration`, `years and months duration`, `Any`.
- A structure is a list of `itemComponent`s; a component names a type (`tTier`) or nests its own
  components (`address`). A list is `isCollection="true"` plus the element type.
- `allowedValues` is not enforced: an input of `150` for a type with `[0..100]` passes through
  unchanged. It does not order PRIORITY or OUTPUT ORDER tables either; that is `outputValues`.
- Mistake: `<itemDefinition id="tAmount" name="tAmount" typeRef="number"/>`. The attribute is
  ignored and the type becomes `Any` (`dmn_validate`: `cannot add Any and number`).

## inputData

```xml
<inputData id="in_lines" name="lines">
  <variable id="var_lines" name="lines" typeRef="tLines"/>
</inputData>
```

- `name` (repeated on `variable`) is the key in the input context and the name FEEL uses.
- A typed `date`, `time` or duration input accepts its ISO string: `"2026-03-01"`, `"PT1H"`, `"P1M"`.
- Mistake: a value of the wrong type is an error, not a null: `"abc"` for a `number` input fails
  with `type mismatch: expected number, but got string`. A missing input is `null`
  (`dmn_evaluate` and `dmn_test` warn about it).

## decision and informationRequirement

```xml
<decision id="d_gross" name="Gross">
  <variable id="var_gross" name="Gross" typeRef="number"/>
  <informationRequirement id="ir_gross_total">
    <requiredInput href="#in_total"/>
  </informationRequirement>
  <informationRequirement id="ir_gross_vat">
    <requiredDecision href="#d_vat"/>
  </informationRequirement>
  <literalExpression id="le_gross"><text>total + Vat</text></literalExpression>
</decision>
```

- Child order: `variable`, `informationRequirement*`, `knowledgeRequirement*`, then exactly one of the
  twelve expression elements. One requirement per dependency, `href="#<id>"`
  (`href="<namespace>#<id>"` for an imported element). FEEL refers to the dependency by `name`.
- Mistake: using a decision in FEEL without a `requiredDecision` for it. It fails at evaluation
  (`unknown identifier Vat`) and `dmn_validate` does not report it. An input data is in scope
  without its requirement, but declare it anyway so the DRG shows the dependency.

## businessKnowledgeModel and knowledgeRequirement

```xml
<businessKnowledgeModel id="bkm_discount" name="discountFor">
  <variable id="var_bkm_discount" name="discountFor" typeRef="number"/>
  <encapsulatedLogic>
    <formalParameter id="fp_amount" name="amount" typeRef="number"/>
    <formalParameter id="fp_percent" name="percent" typeRef="number"/>
    <literalExpression id="le_bkm_discount"><text>amount * percent / 100</text></literalExpression>
  </encapsulatedLogic>
</businessKnowledgeModel>
```

In every decision that calls it, after its informationRequirements:

```xml
<knowledgeRequirement id="kr_discount"><requiredKnowledge href="#bkm_discount"/></knowledgeRequirement>
```

- `encapsulatedLogic` is the function: its `formalParameter`s, then one body. The `variable` typeRef
  is the return type. The body may be a literalExpression, decisionTable, context or
  functionDefinition; put a `for`, `filter`, `conditional` and so on inside a context entry
  (the `businessKnowledgeModel` example from `dmn_examples` has a decision table body).
- Call it with an [invocation](#invocation), or in FEEL: `discountFor(amount: total, percent: 5)` or
  positionally `discountFor(total, 5)`.
- Mistake: no `knowledgeRequirement`. It still evaluates, but `dmn_validate` warns and the DRG hides
  the dependency.

## decisionService

```xml
<decisionService id="ds_pricing" name="Pricing">
  <variable id="var_pricing" name="Pricing" typeRef="tOffer"/>
  <outputDecision href="#d_offer"/>
  <encapsulatedDecision href="#d_base"/>
  <inputDecision href="#d_score"/>
  <inputData href="#in_applicant"/>
</decisionService>
```

- Child order: `variable`, `outputDecision+`, `encapsulatedDecision*`, `inputDecision*`, `inputData*`.
- Parameters: the input data, then the input decisions, in listed order: `Pricing(applicant, Score)`.
- One output decision returns its value. Several return a context keyed by decision name:
  `{"Offer": {...}, "BaseLimit": 300}`.
- `dmn_evaluate` / `dmn_test` take the service name or id as `decision`, and its parameters as inputs.
- Called from a decision: `<requiredKnowledge href="#ds_pricing"/>` in a `knowledgeRequirement`, plus
  an invocation of `Pricing` binding `applicant` and `Score`, or the FEEL call above.
- Mistake: expecting the service to compute an input decision. It is a parameter: the value passed
  in is used as is, and a missing one is null (`cannot perform arithmetic operation Star with null
  operand`).

## import

```xml
<import name="rates"
        namespace="https://example.com/dmn/rates"
        importType="https://www.omg.org/spec/DMN/20230324/MODEL/"
        locationURI="rates.dmn"/>
```

| Imported element | How the importing model references it |
|---|---|
| itemDefinition | `typeRef="rates.tParcel"` |
| businessKnowledgeModel | `<requiredKnowledge href="https://example.com/dmn/rates#bkm_rate"/>`, then invocation callee `rates.rateFor` or FEEL `rates.rateFor(kilos)` |
| decision | `<requiredDecision href="https://example.com/dmn/rates#d_vat_rate"/>`, then FEEL `rates.VatRate` |
| inputData | supplied nested under the import name: `{"rates": {"country": "CZ"}}` |

- `namespace` must equal the imported model's `namespace` attribute. `locationURI` is relative to the
  importing file. `dmn_validate`, `dmn_evaluate` and `dmn_test` resolve imports only with `model`
  (a path), not with inline `xml`.
- Mistake: dropping the prefix. `rateFor(kilos)` fails with `unknown identifier rateFor`; the prefix
  is the import `name`.

## Positions

The twelve expression elements: literalExpression, decisionTable, context, invocation, relation,
list, functionDefinition, conditional, for, some, every, filter.

| Position | Runs |
|---|---|
| a decision's logic, a contextEntry, an invocation binding and its called function, the if/then/else of a conditional, the in/return of a for, the in/satisfies of some and every, the in/match of a filter, a list item, a relation row cell | all twelve |
| a businessKnowledgeModel's `encapsulatedLogic` | only literalExpression, decisionTable, context, functionDefinition. Wrap the rest in a context entry, or move it into the invoking decision |
| a functionDefinition body | only literalExpression, functionDefinition. Write the body as FEEL, or use a BKM, which also runs a decisionTable and a context |
| a decisionTable cell (inputExpression, inputEntry, outputEntry, inputValues, outputValues) | no boxed element: FEEL in `<text>`. Put the logic in a BKM and call it from the cell |

`dmn_validate` reports an element in the wrong position as an error.

## literalExpression

```xml
<literalExpression id="le_vat"><text>total * 0.21</text></literalExpression>
```

- Use: one formula or a member access (`customer.address.country = "CZ"`).
- Mistake: burying structure in FEEL. `dmn_validate` warns on if/then/else and on inline `{...}`
  contexts in a literal; use conditional, context, for, some, every or filter instead.

## decisionTable

Full shape, hit policies, unary tests and the completeness checklist: `decision-tables.md`.

- Use: rules over a few inputs. Mistake: leaving out `hitPolicy`, which defaults to UNIQUE.

## context

Returns the map of its entries:

```xml
<context id="ctx_totals">
  <contextEntry>
    <variable id="ce_net" name="net" typeRef="number"/>
    <literalExpression id="le_net"><text>total</text></literalExpression>
  </contextEntry>
  <contextEntry>
    <variable id="ce_vat" name="vat" typeRef="number"/>
    <literalExpression id="le_ctx_vat"><text>net * 0.21</text></literalExpression>
  </contextEntry>
  <contextEntry>
    <variable id="ce_gross" name="gross" typeRef="number"/>
    <literalExpression id="le_ctx_gross"><text>net + vat</text></literalExpression>
  </contextEntry>
</context>
```

`{"net": 100, "vat": 21, "gross": 121}` for `total = 100`. A last entry without `<variable>` is the
result entry: the context returns its value instead of the map.

```xml
<context id="ctx_payable">
  <contextEntry>
    <variable id="ce_fee" name="fee" typeRef="number"/>
    <literalExpression id="le_p_fee"><text>Totals.gross * 0.01</text></literalExpression>
  </contextEntry>
  <contextEntry>
    <literalExpression id="le_p_result"><text>Totals.gross + fee</text></literalExpression>
  </contextEntry>
</context>
```

- Use: a structured result (type the decision with a matching itemDefinition), or named steps.
- Mistake: an entry sees only the entries above it. Referencing a later one fails at evaluation
  (`unknown identifier b`), and `dmn_validate` does not report it.

## invocation

```xml
<invocation id="inv_discount">
  <literalExpression id="le_inv_callee"><text>discountFor</text></literalExpression>
  <binding>
    <parameter id="p_amount" name="amount"/>
    <literalExpression id="le_bind_amount"><text>total</text></literalExpression>
  </binding>
  <binding>
    <parameter id="p_percent" name="percent"/>
    <literalExpression id="le_bind_percent"><text>10</text></literalExpression>
  </binding>
</invocation>
```

- The first child names the callee: a BKM, a decision service, or `importName.bkmName`. Each binding
  is a `<parameter name>` plus one expression (any of the twelve).
- Use: calling a BKM or service with named arguments; the `nested` example from `dmn_examples`
  nests it in a for.
- Mistake: a `parameter name` that is not a `formalParameter` of the callee. `dmn_validate` reports
  it and evaluation fails (`unknown parameter 'value' in invocation of 'feeFor'`). A parameter with
  no binding is passed as null (warning).

## relation

```xml
<relation id="rel_rates">
  <column id="col_country" name="country" typeRef="string"/>
  <column id="col_rate" name="rate" typeRef="number"/>
  <row id="row_cz">
    <literalExpression id="le_cz_country"><text>"CZ"</text></literalExpression>
    <literalExpression id="le_cz_rate"><text>0.21</text></literalExpression>
  </row>
  <row id="row_de">
    <literalExpression id="le_de_country"><text>"DE"</text></literalExpression>
    <literalExpression id="le_de_rate"><text>0.19</text></literalExpression>
  </row>
</relation>
```

- Evaluates to a list of contexts keyed by column name. Type the decision with an `isCollection`
  itemDefinition of the row type. Look up with a filter: `VatRates[country = "CZ"].rate[1]` is `0.21`.
- Use: constant tabular data inside the model.
- Mistake: a row with fewer cells than columns. It fails at evaluation (`row row_1 has 1
  expressions, expected 2 columns`); `dmn_validate` does not report it. One cell per column, in
  column order.

## list

```xml
<list id="list_thresholds">
  <literalExpression id="le_thr_1"><text>100</text></literalExpression>
  <literalExpression id="le_thr_2"><text>total / 2</text></literalExpression>
</list>
```

- Use: a fixed list whose items are computed (`[100, 150]` for `total = 300`). Records belong in a
  relation.
- Mistake: bare `<text>` items. Each item is an expression element; `<list><text>1</text></list>`
  fails at evaluation with `unsupported expression type: text`.

## functionDefinition

Most often a context entry, called by a later entry:

```xml
<contextEntry>
  <variable id="ce_fee_fn" name="fee"/>
  <functionDefinition id="fd_fee">
    <formalParameter id="fp_fee_amount" name="amount" typeRef="number"/>
    <literalExpression id="le_fee_body"><text>amount * 0.02 + 1</text></literalExpression>
  </functionDefinition>
</contextEntry>
<contextEntry>
  <literalExpression id="le_net_after"><text>total - fee(total)</text></literalExpression>
</contextEntry>
```

- Use: a local helper. Logic used by several decisions belongs in a BKM. The engine runs FEEL bodies
  only and ignores `kind`.
- Mistake: a context, decision table or other boxed body. The body runs only a literalExpression or
  a functionDefinition; `dmn_validate` reports anything else.

## conditional

```xml
<conditional id="cond_band">
  <if><literalExpression id="le_if"><text>total &gt;= 1000</text></literalExpression></if>
  <then><literalExpression id="le_then"><text>"large"</text></literalExpression></then>
  <else><literalExpression id="le_else"><text>"small"</text></literalExpression></else>
</conditional>
```

- Use: one branch point. Several conditions over the same inputs are a decision table.
- Mistake: a condition that can be null. The boxed `if` must be boolean: with `total` missing it
  fails (`must evaluate to boolean, got feel.NullValue`), where the FEEL
  `if total >= 1000 then ... else ...` would return the else value. Guard it, e.g.
  `total != null and total >= 1000`.

## for

```xml
<for id="for_totals" iteratorVariable="line">
  <in><literalExpression id="le_for_in"><text>lines</text></literalExpression></in>
  <return><literalExpression id="le_for_return"><text>line.price * line.qty</text></literalExpression></return>
</for>
```

- Returns a list, one `return` value per element (`[6, 1000]`); type the decision `isCollection`.
  `return` can be a context to build a record per element (the `nested` example from
  `dmn_examples`).
- Mistake: referring to the element as `item`. Only the name in `iteratorVariable` is bound
  (`unknown identifier item`).

## some and every

```xml
<some id="some_bulk" iteratorVariable="line">
  <in><literalExpression id="le_some_in"><text>lines</text></literalExpression></in>
  <satisfies><literalExpression id="le_some_sat"><text>line.qty &gt; 100</text></literalExpression></satisfies>
</some>
```

`every` has the same children: `<every id="every_priced" iteratorVariable="line">` with
`line.price &gt; 0` in `satisfies`.

- Use: a boolean over a collection. On an empty list `some` is `false` and `every` is `true`.
- Mistake: as with `for`, the element is the `iteratorVariable`, not `item`.

## filter

```xml
<filter id="filter_bulk">
  <in><literalExpression id="le_filter_in"><text>lines</text></literalExpression></in>
  <match><literalExpression id="le_filter_match"><text>item.qty &gt;= 10</text></literalExpression></match>
</filter>
```

- Returns the elements for which `match` is true, same type as `in`. The element is always `item`;
  there is no `iteratorVariable`.
- Mistake: a bare component name. `qty >= 10` fails at evaluation (`unknown identifier qty`) and
  `dmn_validate` does not report it; write `item.qty`.
