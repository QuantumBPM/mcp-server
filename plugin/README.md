# QuantumBPM: BPMN, DMN and FEEL

Skills that teach Claude to model executable BPMN processes, DMN decisions and
FEEL expressions for the [QuantumBPM](https://quantumbpm.com) engine, and to
prove them before handing them over: every model is validated, every decision
is tested rule by rule, and every process is dry run through its happy path and
its exceptions.

| Skill | What it does |
|---|---|
| `quantumbpm:bpmn` | Executable processes with QuantumBPM's `quantum:` extensions: service and user tasks, workers, timers, messages, errors, gateways, sub-processes, multi-instance and call activities, plus diagram layout for the modeler |
| `quantumbpm:dmn` | DMN 1.5 decision models: requirement graphs, typed item definitions, decision tables and hit policies, boxed expressions, business knowledge models, decision services, and the test suite that proves them |
| `quantumbpm:feel` | FEEL expressions that hold up at runtime: names with spaces, null handling, exact decimals, dates and durations, filters and contexts, and the built-in functions, each snippet with a link that opens it in the [FEEL playground](https://feel-playground.quantumbpm.com/) |

## Works best with the QuantumBPM MCP server

The skills use the [QuantumBPM MCP server](https://quantumbpm.com/docs/sdks/mcp-server)
when it is connected: it embeds the engine, so `dmn_test`, `bpmn_dry_run` and
`feel_eval` return what a deployment returns. Without it the skills still
write the models and their test scenarios, and say that they are unverified.

## Links

- Documentation: https://quantumbpm.com/docs
- Free local devserver: https://quantumbpm.com/docs/general/getting-started/local-development
- Support: support@quantumbpm.com

The skills are licensed under the MIT licence in `LICENSE`.
