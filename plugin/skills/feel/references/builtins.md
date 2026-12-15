# FEEL built-in functions

Signatures read `name(parameter, optional?): result`, and `item...` takes any number of positional arguments. Named arguments use the exact parameter names, spaces included, in any order: `substring(string: "foobar", start position: 3, length: 2)` -> `"ob"`.
Every example below ran on the QuantumBPM engine. "error" means the evaluation fails (strict mode, the default). A `null` or wrongly typed argument is an error unless the entry says otherwise.

## Contents

- [String](#string)
- [Number](#number)
- [Boolean](#boolean)
- [List](#list)
- [Date and time](#date-and-time)
- [Range](#range)
- [Context](#context)
- [Extensions (QuantumBPM-only)](#extensions-quantumbpm-only)
- [Easy to get wrong](#easy-to-get-wrong)

## String

Positions are 1-based and a negative position counts from the end. `replace`, `split`, `matches` and `extract` take a regular expression. `contains`, `starts with`, `ends with`, `substring before` and `substring after` take plain text. All comparisons are case-sensitive.

- `string(from): string`: any value as text. Numbers keep their scale. `string(null)` is `null`.
  `string(1.50)` -> `"1.50"`; `string(date("2026-10-24"))` -> `"2026-10-24"`; `string(duration("PT90M"))` -> `"PT1H30M"`; `string([1, 2])` -> `"[1, 2]"`
- `string length(string): number`: Unicode characters.
  `string length("Zürich")` -> `6`; `string length(123)` -> error
- `upper case(string): string`
  `upper case("hello World")` -> `"HELLO WORLD"`
- `lower case(string): string`
  `lower case("HELLO World")` -> `"hello world"`
- `substring(string, start position, length?): string`: the rest of the string without `length`. A start of 0 or past the end gives `""`, a length past the end stops at the end.
  `substring("foobar", 3)` -> `"obar"`; `substring("foobar", -2, 1)` -> `"a"`; `substring("foobar", 2, 100)` -> `"oobar"`; `substring("foobar", 0)` -> `""`
- `substring before(string, match): string`: `""` when `match` does not occur.
  `substring before("ada@example.com", "@")` -> `"ada"`; `substring before("foobar", "xyz")` -> `""`
- `substring after(string, match): string`: `""` when `match` does not occur.
  `substring after("ada@example.com", "@")` -> `"example.com"`; `substring after("foobar", "xyz")` -> `""`
- `replace(input, pattern, replacement, flags?): string`: replaces every match, `$1`, `$2` insert groups. Flags: `i` ignore case, `s` dot matches newline, `m` `^`/`$` at line breaks, `x` ignore whitespace in the pattern. A pattern that matches `""` is an error.
  `replace("2026-10-24", "(\d+)-(\d+)-(\d+)", "$3.$2.$1")` -> `"24.10.2026"`; `replace("Abc", "a", "x", "i")` -> `"xbc"`; `replace("a.b.c", "\.", "-")` -> `"a-b-c"`; `replace("abc", "", "x")` -> error
- `contains(string, match): boolean`: strings only, use `list contains` for lists. Every string contains `""`.
  `contains("foobar", "ob")` -> `true`; `contains("foobar", "OB")` -> `false`
- `starts with(string, match): boolean`
  `starts with("QB-2026-001", "QB-")` -> `true`; `starts with("foobar", "bar")` -> `false`
- `ends with(string, match): boolean`
  `ends with("invoice.pdf", ".pdf")` -> `true`
- `string join(list, delimiter?, prefix?, suffix?): string`: skips `null` items, any other non-string item is an error. `prefix` and `suffix` wrap the whole result.
  `string join(["a", null, "c"], "-")` -> `"a-c"`; `string join(["a", "b"], ", ", "[", "]")` -> `"[a, b]"`; `string join([], ", ")` -> `""`; `string join([1, 2], ", ")` -> error
- `split(string, delimiter): list<string>`: the delimiter is a regex, empty parts are kept.
  `split("a , b,c", "\s*,\s*")` -> `["a", "b", "c"]`; `split("a;b;;c", ";")` -> `["a", "b", "", "c"]`; `split("v1.2.3", "\.")` -> `["v1", "2", "3"]`
- `matches(input, pattern, flags?): boolean`: matches anywhere unless anchored with `^`/`$`. Flags as for `replace`. An invalid pattern is an error.
  `matches("foobar", "^bar")` -> `false`; `matches("QB-2026-001", "^QB-\d{4}-\d{3}$")` -> `true`; `matches("FooBar", "foobar", "i")` -> `true`; `matches("abc", "[")` -> error

## Number

Numbers are exact decimals: `0.1 + 0.2 = 0.3` is `true`. How the rounding functions treat a tie:

| Function | `2.5` | `-2.5` | `1.125` at scale 2 |
|---|---|---|---|
| `round up` (away from zero) | `3` | `-3` | `1.13` |
| `round down` (toward zero) | `2` | `-2` | `1.12` |
| `round half up` (tie away from zero) | `3` | `-3` | `1.13` |
| `round half down` (tie toward zero) | `2` | `-2` | `1.12` |
| `decimal` (tie to even) | `2` | `-2` | `1.12` |
| `ceiling` (toward positive) | `3` | `-2` | `1.13` |
| `floor` (toward negative) | `2` | `-3` | `1.12` |

- `abs(n): number`: also takes a duration.
  `abs(-1.5)` -> `1.5`; `abs(duration("-PT1H"))` -> `duration("PT1H")`
- `ceiling(n, scale?): number`
  `ceiling(-1.4)` -> `-1`; `ceiling(1.234, 2)` -> `1.24`
- `floor(n, scale?): number`
  `floor(-1.6)` -> `-2`; `floor(1.236, 2)` -> `1.23`
- `round up(n, scale): number`: away from zero.
  `round up(-5.5, 0)` -> `-6`; `round up(1.121, 2)` -> `1.13`
- `round down(n, scale): number`: toward zero, drops the extra digits.
  `round down(-5.5, 0)` -> `-5`; `round down(1.129, 2)` -> `1.12`
- `round half up(n, scale): number`: nearest, a tie goes away from zero (commercial rounding).
  `round half up(1.125, 2)` -> `1.13`; `round half up(-5.5, 0)` -> `-6`
- `round half down(n, scale): number`: nearest, a tie goes toward zero.
  `round half down(1.125, 2)` -> `1.12`; `round half down(1.126, 2)` -> `1.13`
- `decimal(n, scale): number`: nearest, a tie goes to the even neighbour (banker's rounding).
  `decimal(1/3, 2)` -> `0.33`; `decimal(2.5, 0)` -> `2`; `decimal(1.135, 2)` -> `1.14`
- `modulo(dividend, divisor): number`: the result has the sign of the divisor. A divisor of 0 is an error.
  `modulo(-10, 3)` -> `2`; `modulo(10, -3)` -> `-2`; `modulo(10.5, 3)` -> `1.5`; `modulo(10, 0)` -> error
- `sqrt(number): number`: a negative number is an error.
  `sqrt(2.25)` -> `1.5`; `sqrt(-1)` -> error
- `exp(number): number`
  `exp(0)` -> `1`; `decimal(exp(1), 4)` -> `2.7183`
- `log(number): number`: natural logarithm, 0 or negative is an error. Base 10: divide by `log(10)`.
  `decimal(log(10), 4)` -> `2.3026`; `decimal(log(1000) / log(10), 4)` -> `3`; `log(0)` -> error
- `even(number): boolean`: a fractional number is an error.
  `even(-2)` -> `true`; `even(1.5)` -> error
- `odd(number): boolean`: a fractional number is an error.
  `odd(3)` -> `true`; `odd(0)` -> `false`
- `number(from, grouping separator?, decimal separator?): number`: parses a string. Without separators it must be a plain number.
  `number("1,000.50", ",", ".")` -> `1000.50`; `number("1.000,50", ".", ",")` -> `1000.50`; `number("1,000")` -> error

## Boolean

- `not(negand): boolean`: positional only, `not(negand: true)` is a parse error. A non-boolean is an error.
  `not(5 > 3)` -> `false`; `not(null)` -> `null`; `not(5)` -> error
- `is(value1, value2): boolean`: same value and same type. Use `instance of` to test the type of one value.
  `is(5, "5")` -> `false`; `is(duration("P1Y"), duration("P12M"))` -> `true`; `is(date("2026-01-01"), date and time("2026-01-01T00:00:00"))` -> `false`

## List

Positions are 1-based, a negative position counts from the end, and a position outside the list is an error. `min`, `max`, `sum`, `product`, `mean`, `median`, `stddev`, `mode`, `all` and `any` also take their items as separate arguments (`sum(1, 2, 3)` -> `6`). `append`, `concatenate` and `union` take positional arguments only.

- `list contains(list, element): boolean`: compares by value, without type conversion, and can look for `null`. `x in list` is the same test.
  `list contains([[1, 2]], [1, 2])` -> `true`; `list contains([1, null], null)` -> `true`; `list contains([1, 2], "1")` -> `false`
- `count(list): number`: `null` items count, a nested list counts as one.
  `count([null, null])` -> `2`; `count([[1, 2], [3]])` -> `2`
- `min(list): any`: numbers, strings, dates or durations. An empty list or any `null` item gives `null`.
  `min(["pear", "apple"])` -> `"apple"`; `min([1, null, 3])` -> `null`; `min([1, null, 3][item != null])` -> `1`; `min([])` -> `null`
- `max(list): any`: as `min`.
  `max(1, 2, 3)` -> `3`; `max([duration("PT1H"), duration("PT30M")])` -> `duration("PT1H")`
- `sum(list): number`: an empty list or any `null` item gives `null`.
  `sum([{price: 10}, {price: 5}].price)` -> `15`; `sum([])` -> `null`; `sum([1, null])` -> `null`
- `product(list): number`: an empty list is an error.
  `product(2, 3, 4)` -> `24`; `product([])` -> error
- `mean(list): number`
  `mean([1, 2])` -> `1.5`; `mean([])` -> `null`
- `median(list): number`: mean of the two middle values for an even count.
  `median([8, 2, 5, 3, 4])` -> `4`; `median([6, 1, 2, 3])` -> `2.5`; `median([])` -> `null`
- `stddev(list): number`: sample standard deviation, needs at least two items.
  `decimal(stddev([2, 4, 7, 5]), 4)` -> `2.0817`; `stddev([1])` -> error
- `mode(list): list<number>`: the most frequent values, sorted. A tie returns all of them.
  `mode([6, 3, 9, 6, 6])` -> `[6]`; `mode([6, 1, 9, 6, 1])` -> `[1, 6]`; `mode([])` -> `[]`
- `all(list): boolean`: `null` when no item is `false` but some are `null`. A non-boolean item is an error.
  `all([])` -> `true`; `all([true, null])` -> `null`; `all([false, null])` -> `false`
- `any(list): boolean`: `null` when no item is `true` but some are `null`.
  `any([])` -> `false`; `any([false, null])` -> `null`; `any([true, null])` -> `true`
- `sublist(list, start position, length?): list`: the rest of the list without `length`.
  `sublist([4, 5, 6], 2)` -> `[5, 6]`; `sublist([4, 5, 6], 1, 2)` -> `[4, 5]`; `sublist([4, 5, 6], -1)` -> `[6]`; `sublist([4, 5, 6], 5)` -> error
- `append(list, item...): list`: a list passed as an item is added as one element.
  `append([1], 2, 3)` -> `[1, 2, 3]`; `append([1], [2, 3])` -> `[1, [2, 3]]`
- `concatenate(list...): list`: keeps duplicates.
  `concatenate([1], [2], [3, 4])` -> `[1, 2, 3, 4]`; `concatenate([1], [1])` -> `[1, 1]`
- `insert before(list, position, newItem): list`: use `append` to add at the end.
  `insert before([1, 3], 2, 2)` -> `[1, 2, 3]`; `insert before([1, 3], -1, 2)` -> `[1, 2, 3]`; `insert before([1, 3], 3, 4)` -> error
- `remove(list, position): list`: to remove by value, filter instead.
  `remove([1, 2, 3], -1)` -> `[1, 2]`; `[1, 2, 3, 2][item != 2]` -> `[1, 3]`
- `reverse(list): list`
  `reverse([1, 2, 3])` -> `[3, 2, 1]`
- `index of(list, match): list<number>`: every position of `match`.
  `index of([1, 2, 3, 2], 2)` -> `[2, 4]`; `index of(["a", "b"], "c")` -> `[]`
- `union(list...): list`: joins and removes duplicates, the first occurrence wins.
  `union([1, 1], [2], [3, 1])` -> `[1, 2, 3]`
- `distinct values(list): list`: the first occurrence wins. Lists and contexts compare by value.
  `distinct values([1, 2, 3, 2, 1])` -> `[1, 2, 3]`; `distinct values([{a: 1}, {a: 1}])` -> `[{a: 1}]`
- `flatten(list): list`: at every depth.
  `flatten([[1, 2], [[3]], 4])` -> `[1, 2, 3, 4]`
- `sort(list, precedes): list`: `precedes(a, b)` returns `true` when `a` goes first. Required, there is no default order.
  `sort([3, 1, 4, 2], function(x, y) x > y)` -> `[4, 3, 2, 1]`; `sort([{n: 2}, {n: 1}], function(a, b) a.n < b.n)` -> `[{n: 1}, {n: 2}]`; `sort([3, 1])` -> error
- `list replace(list, position, newItem): list` or `list replace(list, match, newItem): list`: with a function `match(item, newItem)`, replaces every item it returns `true` for.
  `list replace([2, 4, 7, 8], -1, 0)` -> `[2, 4, 7, 0]`; `list replace([2, 4, 7, 8], function(item, newItem) item < newItem, 5)` -> `[5, 5, 7, 8]`; `list replace([1, 2], 5, 0)` -> error

## Date and time

Typed values. `@"2026-10-24"` is a literal for `date("2026-10-24")`, and parts are properties (`date("2026-10-24").year` -> `2026`). Arithmetic and string inputs: see [Easy to get wrong](#easy-to-get-wrong).

- `date(from): date` or `date(year, month, day): date`: from a `YYYY-MM-DD` string or a date and time. No other string format; a day that does not exist is an error.
  `date(2026, 10, 24)` -> `date("2026-10-24")`; `date(date and time("2026-10-24T10:30:00"))` -> `date("2026-10-24")`; `date(replace("24.10.2026", "(\d+)\.(\d+)\.(\d+)", "$3-$2-$1"))` -> `date("2026-10-24")`; `date("2026-02-30")` -> error
- `time(from): time` or `time(hour, minute, second, offset?): time`: `offset` is a duration. A string may carry an offset or a zone name.
  `time(10, 30, 0, duration("PT2H"))` -> `time("10:30:00+02:00")`; `time("10:30:00@Europe/Bratislava")` -> `time("10:30:00@Europe/Bratislava")`; `time("25:00:00")` -> error
- `date and time(from): date and time` or `date and time(date, time): date and time`: a date-only string gives midnight.
  `date and time("2026-10-24")` -> `date and time("2026-10-24T00:00:00")`; `date and time(date("2026-10-24"), time("10:30:00"))` -> `date and time("2026-10-24T10:30:00")`
- `date and time(date, timezone): date and time` (**QuantumBPM-only**): the same instant in another zone. `timezone` is a zone name, `"Z"` or an offset; a value without a zone is read as UTC.
  `date and time(@"2020-07-31T14:27:30@Europe/Berlin", "America/Los_Angeles")` -> `date and time("2020-07-31T05:27:30@America/Los_Angeles")`; `date and time(@"2020-07-31T14:27:30", "Z")` -> `date and time("2020-07-31T14:27:30Z")`; `date and time(@"2020-07-31T14:27:30Z", "Mars/Olympus")` -> error
- `duration(from): duration`: ISO 8601 only. Day and time durations are normalised.
  `duration("PT90M")` -> `duration("PT1H30M")`; `duration("P1W")` -> `duration("P7D")`; `duration("1 hour")` -> error
- `years and months duration(from, to): duration`: whole years and months between two dates or date and times, negative when `to` is earlier.
  `years and months duration(date("2024-01-15"), date("2026-10-24"))` -> `duration("P2Y9M")`; `years and months duration(date("2026-10-24"), date("2024-01-15"))` -> `duration("-P2Y9M")`; `years and months duration(date("1990-05-20"), date("2026-10-24")).years` -> `36`
- `day of year(date): number`
  `day of year(date("2026-02-01"))` -> `32`; `day of year(date("2024-12-31"))` -> `366`
- `day of week(date): string`: English name.
  `day of week(date("2026-10-24"))` -> `"Saturday"`
- `month of year(date): string`: English name.
  `month of year(date("2026-10-24"))` -> `"October"`
- `week of year(date): number`: ISO 8601 week (Monday start, week 1 holds the first Thursday).
  `week of year(date("2026-10-24"))` -> `43`; `week of year(date("2021-01-03"))` -> `53`
- `last day of month(date): date`
  `last day of month(date("2024-02-10"))` -> `date("2024-02-29")`
- `today(): date`: changes daily, so pass the date in as an input where results must be repeatable.
  `today() instance of date` -> `true`
- `now(): date and time`: same advice as `today()`.
  `now() instance of date and time` -> `true`

## Range

A point, or a range endpoint, can be a number, string, date, time, date and time or duration, and both arguments must hold the same type (`before(1, "a")` -> error). `[` includes an endpoint, `(` excludes it. `interval`, `interval1` and `interval2` are accepted as aliases of `range`, `range1` and `range2`. All return boolean except `range()`.

- `range(from): range`: parses bracket notation. Endpoints are FEEL literals; an empty endpoint leaves that side open.
  `5 in range("[1..10]")` -> `true`; `3 in range("[2..)")` -> `true`; `date("2026-05-01") in range("[date(\"2026-01-01\")..date(\"2026-12-31\")]")` -> `true`; `range(">= 5")` -> error
- `before(point1, point2)`, `before(point, range)`, `before(range, point)`, `before(range1, range2)`: the first ends before the second starts. Excluded endpoints count.
  `before(1, (1..5])` -> `true`; `before([1..5), [5..10])` -> `true`; `before([1..5], [5..10])` -> `false`
- `after(point1, point2)`, `after(point, range)`, `after(range, point)`, `after(range1, range2)`: the first starts after the second ends.
  `after(12, [2..5])` -> `true`; `after((5..10], [1..5])` -> `true`; `after([5..10], [1..5])` -> `false`
- `meets(range1, range2)`: `range1` ends where `range2` starts, both include that point.
  `meets([1..5], [5..10])` -> `true`; `meets([1..5), [5..10])` -> `false`
- `met by(range1, range2)`: `range1` starts where `range2` ends, both include that point.
  `met by([5..10], [1..5])` -> `true`; `met by([5..10], [1..5))` -> `false`
- `overlaps(range1, range2)`: at least one shared point.
  `overlaps([1..5], [5..8])` -> `true`; `overlaps([1..5), [5..8])` -> `false`
- `overlaps before(range1, range2)`: they overlap, `range1` starts first and ends inside `range2`.
  `overlaps before([1..5], [3..8])` -> `true`; `overlaps before([3..8], [1..5])` -> `false`
- `overlaps after(range1, range2)`: they overlap, `range2` starts first and ends inside `range1`.
  `overlaps after([3..8], [1..5])` -> `true`; `overlaps after([1..5], [3..8])` -> `false`
- `finishes(point, range)`, `finishes(range1, range2)`: the first ends where the range ends, and the range includes its end.
  `finishes(5, [1..5])` -> `true`; `finishes(5, [1..5))` -> `false`; `finishes([3..5], [1..5])` -> `true`
- `finished by(range, point)`, `finished by(range1, range2)`: the range ends where the second argument ends.
  `finished by([1..5], [3..5])` -> `true`; `finished by([1..5], 4)` -> `false`
- `includes(range, point)`, `includes(range1, range2)`: contains the point or the whole second range.
  `includes([1..10], [4..6])` -> `true`; `includes((1..10], 1)` -> `false`
- `during(point, range)`, `during(range1, range2)`: `includes` with the arguments swapped.
  `during(5, [1..10])` -> `true`; `during(1, (1..10])` -> `false`
- `starts(point, range)`, `starts(range1, range2)`: the first starts where the range starts, and the range includes its start.
  `starts([1..3], [1..5])` -> `true`; `starts(1, (1..5])` -> `false`
- `started by(range, point)`, `started by(range1, range2)`: the range starts where the second argument starts.
  `started by([1..5], 1)` -> `true`; `started by([1..5], 2)` -> `false`
- `coincides(point1, point2)`, `coincides(range1, range2)`: equal points, or the same endpoints with the same brackets.
  `coincides(5, 5)` -> `true`; `coincides([1..5], (1..5])` -> `false`

## Context

- `get value(m, key): any`: `null` when the key is missing. A list of keys follows a nested path (the named argument is still `key`).
  `get value({a: {b: 2}}, ["a", "b"])` -> `2`; `get value({"first name": "Ada"}, "first name")` -> `"Ada"`; `get value({a: 1}, "b")` -> `null`
- `get entries(m): list<context>`: `{key, value}` contexts, sorted by key.
  `get entries({b: 2, a: 1})` -> `[{key: "a", value: 1}, {key: "b", value: 2}]`; `for e in get entries({x: 1, y: 2}) return e.key` -> `["x", "y"]`
- `context(entries): context`: builds a context from `{key, value}` contexts, so keys can be computed. A duplicate key is an error.
  `context(for k in ["x", "y"] return {key: k, value: 0})` -> `{x: 0, y: 0}`; `context([{key: "a", value: 1}, {key: "a", value: 2}])` -> error
- `context put(context, key, value): context` or `context put(context, keys, value): context`: a new context with the value set. A list of `keys` sets a nested value and creates missing levels.
  `context put({a: 1}, "a", 2)` -> `{a: 2}`; `context put({a: {b: 1}}, ["a", "c"], 2)` -> `{a: {b: 1, c: 2}}`; `context put(context: {}, keys: ["a", "b"], value: 1)` -> `{a: {b: 1}}`
- `context merge(contexts): context`: a later key replaces an earlier one. Shallow: a nested context is replaced whole.
  `context merge([{a: 1, b: 1}, {b: 2}])` -> `{a: 1, b: 2}`; `context merge([{a: {x: 1}}, {a: {y: 2}}])` -> `{a: {y: 2}}`

## Extensions (QuantumBPM-only)

Not part of the DMN standard: other engines may lack them or behave differently, so avoid them where a model has to stay portable. Null and error rules are the standard ones, except for `is defined` and `get or else`. The time zone form of `date and time` (see [Date and time](#date-and-time)) is an extension too.

- `is defined(value): boolean`: `false` for `null`, a missing entry, a name not in scope or a value that fails.
  `is defined(1)` -> `true`; `is defined({a: 1}.b)` -> `false`; `is defined(coupon)` (no such variable) -> `false`; `is defined(null[1])` -> `false`
- `get or else(value, default): any`: `default` when `value` is `null`, names nothing in scope or fails. `default` is evaluated only when used.
  `get or else(null, "default")` -> `"default"`; `get or else(discount, 0)` (no such variable) -> `0`; `get or else(1 / 0, 0)` -> `0`
- `assert(value, condition, cause?): any`: `value` when `condition` is `true`, otherwise fails with `cause` as the message, in lenient mode too.
  `assert(4, 4 >= 0)` -> `4`; `assert(-1, -1 >= 0, "amount must not be negative")` -> error "assert: amount must not be negative"
- `from json(value): any`: objects become contexts, numbers stay exact, a date-like string stays a string.
  `from json("{\"a\": 1, \"b\": [true, null]}")` -> `{a: 1, b: [true, null]}`; `from json("\"2023-06-14\"")` -> `"2023-06-14"`; `from json("0.1") + 0.2` -> `0.3`; `from json("{bad")` -> error
- `to json(value): string`: compact JSON. Dates, times and durations become their FEEL strings.
  `to json({a: 1, b: "x"})` -> `"{\"a\":1,\"b\":\"x\"}"`; `to json([1, 2.50])` -> `"[1,2.50]"`; `to json(@"2023-06-14")` -> `"\"2023-06-14\""`; `to json(null)` -> `"null"`
- `is blank(string): boolean`: empty or whitespace only.
  `is blank("   ")` -> `true`; `is blank("hello")` -> `false`
- `trim(string): string`: leading and trailing whitespace only.
  `trim("  hello world  ")` -> `"hello world"`; `trim("hello   world ")` -> `"hello   world"`
- `extract(string, pattern): list<string>`: every regex match. A pattern that matches `""` is an error.
  `extract("references are 1234, 1256, 1378", "12[0-9]*")` -> `["1234", "1256"]`; `extract("abc", "x")` -> `[]`; `extract("abc", "x*")` -> error
- `to base64(value): string`
  `to base64("FEEL")` -> `"RkVFTA=="`
- `from base64(value): string`: input that is not Base64 or not UTF-8 text is an error.
  `from base64("RkVFTA==")` -> `"FEEL"`; `from base64("%%%")` -> error
- `is empty(list): boolean`
  `is empty([])` -> `true`; `is empty([1, 2, 3])` -> `false`
- `duplicate values(list): list`: each repeated value once, in first-seen order. Compares by value.
  `duplicate values([1, 2, 3, 2, 1])` -> `[1, 2]`; `duplicate values([{a: 1}, {a: 1}, {a: 2}])` -> `[{a: 1}]`; `duplicate values(["a", "b"])` -> `[]`
- `partition(list, size): list<list>`: consecutive sublists, the last one holds the rest. `size` must be a positive integer.
  `partition([1, 2, 3, 4, 5], 2)` -> `[[1, 2], [3, 4], [5]]`; `partition([], 2)` -> `[]`; `partition([1, 2], 0)` -> error

## Easy to get wrong

- **Edge positions differ.** `substring("foobar", 0)` -> `""` and `substring("foobar", 2, 100)` -> `"oobar"`, but `sublist([1, 2, 3], 0)`, `sublist([1, 2, 3], 2, 10)` and `sublist([1, 2, 3], 1, 0)` are errors. A filter index out of range is `null`: `[1, 2, 3][4]` -> `null`.
- **Rounding does not pad.** `decimal(1.5, 2)` -> `1.5` and `string(decimal(1.5, 2))` -> `"1.5"`. Arithmetic keeps the larger scale, so `string(decimal(1.5, 2) + 0.00)` -> `"1.50"`.
- **Always pass `scale`.** `round up(5.5)` -> `6` on this engine, but `decimal(2.5)` is an error and the DMN standard requires `scale` on every rounding function except `ceiling` and `floor`.
- **Aggregates and null.** `sum([])`, `sum([1, null])` and `mean([])` -> `null`, `product([])` -> error, `count([null, null])` -> `2`. Filter first: `sum([1, null, 2][item != null])` -> `3`.
- **Regex or plain text.** `split("a.b", ".")` -> `["", "", "", ""]` and `replace("a.b.c", ".", "-")` -> `"-----"`; escape as `"\."`. `contains`, `starts with`, `ends with` and `substring before/after` read `.` literally.
- **Null in string building.** With `missing = null`, `"Name: " + string(missing)` -> error, while `string join(["Name: ", missing])` -> `"Name: "`.
- **`contains` is for strings.** `contains(["a", "b"], "a")` -> error. Use `list contains(["a", "b"], "a")` or `"a" in ["a", "b"]` -> `true`.
- **`sort` and null.** `sort([3, null, 1], function(x, y) x < y)` -> error ("precedes function must return boolean, got null"). Filter out `null` first.
- **Two kinds of duration.** `date - date` is a days and time duration: `date("2026-10-24") - date("2024-01-15")` -> `duration("P1013D")`, and its `.years` is an error. For an age use `years and months duration(from, to).years`. The kinds do not mix: `duration("P1D") + duration("P1M")` and `duration("P1Y") > duration("P360D")` are errors.
- **Month arithmetic clamps.** `date("2026-01-31") + duration("P1M") + duration("P1M")` -> `date("2026-03-28")`, but `date("2026-01-31") + duration("P2M")` -> `date("2026-03-31")`. A month end to a month end counts as a full month: `years and months duration(date("2024-01-31"), date("2024-02-29"))` -> `duration("P1M")`.
- **A date plus hours stays a date.** `date("2026-10-24") + duration("P1DT12H")` -> `date("2026-10-25")`, the hours are dropped. A date and a date and time do not compare: `date("2026-10-24") = date and time("2026-10-24T00:00:00")` -> error.
- **Date strings are only partly coerced.** `day of week("2026-10-24")` -> `"Saturday"`, `"2026-10-24" + duration("P1D")` -> `date("2026-10-25")` and `"2026-10-24" < date("2026-11-01")` -> `true`, but `"2026-10-24" - date("2026-01-01")`, `years and months duration("2024-01-15", "2026-10-24")` and `"2026-10-24".year` are errors. Convert with `date()` first.
- **Zoned and unzoned date and times.** Comparison reads the unzoned one as UTC: `date and time("2026-01-01T00:00:00") = date and time("2026-01-01T00:00:00Z")` -> `true` (`is()` gives `false`). Subtracting one from the other is an error.
- **Range functions fail silently.** A wrong argument shape or order gives `false`, not an error: `includes(5, [1..10])` -> `false`, `meets(1, 2)` -> `false`. Named `point:` and `range:` are taken in the order written, so `includes(point: 5, range: [1..10])` -> `false`. `point1`, `point2`, `range1` and `range2` reorder correctly.
- **Named argument quirks.** `context put` takes `key:` for one key and `keys:` for a path; `get value` takes `key:` for both. `not`, `append`, `concatenate` and `union` take positional arguments only.
