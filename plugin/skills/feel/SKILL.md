---
name: feel
description: Write, explain and debug FEEL expressions (the DMN 1.5 expression language) as the QuantumBPM engine evaluates them, and hand the user a FEEL playground link that runs each snippet with its sample variables. Use it whenever someone writes or fixes a FEEL expression, a decision table input or output entry, a literal expression, or a QuantumBPM BPMN condition or mapping; asks why an expression returns null or fails; or needs date, age, duration, business day, rounding, list, filter, string or context logic in FEEL, even when they don't say "FEEL".
---

# FEEL for QuantumBPM

FEEL (Friendly Enough Expression Language) is the side-effect-free expression
language of DMN 1.5. QuantumBPM evaluates it in its own interpreter, the one
behind its DMN engine (3422 of the 3437 DMN TCK tests) and every expression in
its BPMN processes. Everything below was checked against that engine.

## How to work

1. **Evaluate before you hand it over.** When the QuantumBPM MCP tools are
   available, run every expression through `feel_eval` with realistic variables
   in `context`, and look functions up with `feel_builtins`. Pass `model` (a
   `.dmn` path) when the values should take the types a decision declares. A
   result you ran beats one you reasoned out: FEEL's null rules and decimal
   arithmetic surprise people.
2. **Give the user a link to play with.** For any snippet worth more than a
   glance, build a FEEL playground link with sample variables, so the user can
   open it, see each result and change the inputs. The link is
   `https://feel-playground.quantumbpm.com/?data=` followed by a JSON object
   with two strings, base64-encoded and then URL-encoded:
   - `expression`: the entries, separated by a blank line. Each entry shows
     its own result, so one expression may span lines but never holds a blank
     line. A trailing `// comment` with the expected result helps the reader.
   - `environment`: the sample variables as JSON text, which the playground
     shows in its variables panel, such as `{"birthDate": "1990-05-15"}`.

   Build it by running code, not by hand: the page decodes with `atob` and
   quietly opens its own sample when the data doesn't decode. Escape every
   non-ASCII character as `\uXXXX` in the JSON (`atob` garbles UTF-8), and
   URL-encode the base64, whose `+` would otherwise read as a space. If you
   can't run code, give the snippet and https://feel-playground.quantumbpm.com/
   instead.
3. **Look up, don't recall.** Built-in names contain spaces and their
   parameters have exact names. Check `references/builtins.md` (or
   `feel_builtins`) before using a function you haven't used recently.

## Where FEEL appears

| Place | What goes there |
|---|---|
| DMN literal expression, decision table output entry | A full FEEL expression |
| DMN decision table input entry | A unary test against the column's value (see below) |
| QuantumBPM BPMN attribute | FEEL after a leading `=`; without it the value is a literal. The `bpmn` skill covers which attributes read FEEL |

## The traps

These are the mistakes that pass review and fail at runtime. All results are
the engine's.

**Names may contain spaces.** `Monthly Payment`, `Risk in Category` and
`Price for Item` are single names. `{Monthly Payment: 100}.Monthly Payment` is
`100`. Keywords are lowercase, so `TRUE` is a name, not a boolean.

**Lists are 1-based.** `[10, 20, 30][1]` is `10`, `[10, 20, 30][-1]` is `30`,
and `[10, 20, 30][0]` is `null`, not an error. An index past the end is `null`
too, and arithmetic on it fails ("Plus with null operand").

**Filters and projection.** `[5, 1, 8][item > 2]` is `[5, 8]`. In a list of
contexts the filter names fields directly: `orders[amount > 100]`. A path on a
list projects: `[{a: 1}, {a: 2}].a` is `[1, 2]`.

**Ranges count down too.** `for i in 0..-1 return i` is `[0, -1]`, not an empty
list. Guard any `0..n - 1` loop for `n = 0`. `5 in (1..5)` is `false`,
`5 in [1..5]` is `true`.

**Numbers are exact decimals.** `0.1 + 0.2 = 0.3` is `true`, and scale is kept:
`1.10 + 0` is `1.10`. Rounding needs a rule: `decimal(2.5, 0)` is `2` (half
even), `round half up(2.5, 0)` is `3`. Pick one on purpose for money.

**Strings and numbers don't convert.** `"Total: " + 5` fails ("cannot add
string and number"); write `"Total: " + string(5)`. `"10" = 10` fails in strict
mode instead of being `false`. Date-like strings convert in some places and not
others (`"2026-10-24" < date("2026-11-01")` is `true`, subtracting two date
strings fails), so convert them yourself every time.

**Null spreads quietly.** Logic is three-valued: `null > 1` is `null`, and
`if null then "yes" else "no"` is `"no"`. `sum([])` is `null`, not `0`. Use
`get or else(x, 0)` for a default. `is defined(x)` is `false` for a name that
does not exist, while using that name anywhere else is an error ("unknown
identifier").

**Strict is the default.** A QuantumBPM deployment runs FEEL in strict mode:
a runtime error such as `"10" = 10`, `string length(null)` or `10 / 0` stops
the evaluation and reports the line and column. Lenient mode (FEEL spec
behaviour) turns only the failing part into `null` with a warning. Write
expressions that are correct in strict mode; don't lean on lenient nulls.

## Dates, times and durations

| Expression | Result |
|---|---|
| `date("2024-01-31") + duration("P1M")` | `date("2024-02-29")`, clamped to the month's end |
| `date("2026-03-01") - date("2026-02-01")` | `duration("P28D")`, a days and time duration |
| `(date("2026-12-31") - date("2026-12-01")).days` | `30` |
| `years and months duration(date("1990-05-15"), date("2026-05-15")).years` | `36`, an age in whole years |
| `day of week(date("2026-12-14"))` | `"Monday"` |
| `date and time("2026-12-14T23:30:00@Europe/Paris") + duration("PT1H")` | `2026-12-15T00:30:00@Europe/Paris` |
| `time("10:15:00") + duration("PT50M")` | `time("11:05:00")` |

**Variables often hold dates as strings.** Input from JSON, and every
QuantumBPM process variable, carries a date, time or duration as an ISO-8601
string. Convert before computing: `date(start)`, `date and time(sentAt)`,
`duration(sla)`. With both sides still strings, arithmetic fails
(`end - start`: "cannot subtract string and string") and comparison compares
text: with `elapsed = "P10D"` and `sla = "P9D"`, `elapsed > sla` is `false`
while `duration(elapsed) > duration(sla)` is `true`.

Business days between two dates, end exclusive, guarding the empty range:

```
if date(end) <= date(start) then 0
else count(
  (for i in 0..(date(end) - date(start)).days - 1
   return date(start) + duration("P" + string(i) + "D"))
  [not(day of week(item) in ["Saturday", "Sunday"])]
)
```

From 2026-12-14 to 2026-12-28 this is `10`. Public holidays need a list to
exclude, passed in as data.

## Contexts and lists

- A context is a record: `{name: "Ada", address: {city: "Bratislava"}}`, read
  with `.`: `customer.address.city`. A key with spaces needs no quotes inside
  `{}`; `get value(ctx, "Monthly Payment")` reads one by string.
- `context put({a: 1}, "b", 2)` is `{a: 1, b: 2}`. Contexts are values, so
  "changing" one means building a new one.
- `for x in list return ...`, `some x in list satisfies ...` and
  `every x in list satisfies ...` iterate. `for` over two lists
  (`for a in xs, b in ys return ...`) is a cross product.
- In a DMN model, a structured result reads better as a boxed context than as
  one long context literal; the `dmn` skill covers that.

## Unary tests (decision table input entries)

An input entry tests the column's value, which is implicit:

| Entry | Matches |
|---|---|
| `-` | Anything. A cell may not be empty, write `-` |
| `"gold"`, `42` | Equal to it |
| `< 10`, `>= 18` | The comparison |
| `[1..10]`, `(1..10)`, `[1..10)` | The range; brackets include, parentheses exclude |
| `"a", "b"` | Any of the listed tests |
| `not("a", "b")` | None of them |
| `? > 10`, `starts with(?, "PX")` | The expression is `true`, with `?` as the value |

Output entries and literal expressions are full FEEL, not unary tests.

## Before you answer

- Every expression ran, or you say plainly that it didn't.
- Every edge case you describe to the user (a missing input, an empty list, a
  limit, a bad format) ran too, or is marked as untested. Edge cases are where
  a confident guess is most often wrong.
- Dates and durations coming from variables are converted.
- Nothing relies on `null` turning into `false` or `0`.
- The user got a playground link with sample variables for anything
  non-trivial.
- A QuantumBPM-only extension function (marked in `references/builtins.md`) is
  called out as not portable to other DMN engines.
