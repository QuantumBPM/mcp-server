# QuantumBPM MCP server

An MCP server that gives coding agents a real feedback loop for DMN, FEEL and
BPMN. It embeds the DMN engine and FEEL interpreter the
[QuantumBPM](https://quantumbpm.com) platform evaluates with, so what it reports
about an expression or a decision is what a deployment on the same release does.
The engine passes 3422 of the 3437 tests of the
[DMN TCK](https://dmn-tck.github.io/tck/).

It runs on your machine as a single binary, needs no account, and makes no
network calls unless you connect it to a deployment.

This repository holds the release bundles and a Claude plugin with skills for
BPMN, DMN and FEEL. The documentation is at
[quantumbpm.com/docs/sdks/mcp-server](https://quantumbpm.com/docs/sdks/mcp-server).

## Install

**Claude Desktop and other clients that install MCP bundles:** download
`quantumbpm-mcp-<version>.mcpb` from the
[latest release](https://github.com/QuantumBPM/mcp-server/releases/latest)
and open it.

**Claude Code, Cursor, VS Code and any other client:** install the binary and
register it.

```bash
# macOS and Linux
curl -fsSL https://quantumbpm.com/install-mcp.sh | sh

# Windows
irm https://quantumbpm.com/install-mcp.ps1 | iex
```

The script prints the `claude mcp add` line with the path it installed to.

The server is also listed in the
[MCP Registry](https://registry.modelcontextprotocol.io) as
`com.quantumbpm/dmn-feel-bpmn`.

## Claude plugin

The `plugin/` folder holds three skills, `quantumbpm:bpmn`, `quantumbpm:dmn`
and `quantumbpm:feel`. They teach Claude to model BPMN processes, DMN decisions
and FEEL expressions for the QuantumBPM engine, and to check what it writes
with this server before handing it over: models are validated, decisions
tested and processes dry run. Every FEEL snippet comes with a link that opens
it in the [FEEL playground](https://feel-playground.quantumbpm.com/).

Install the server as above, then add the plugin in Claude Code:

```
/plugin marketplace add QuantumBPM/mcp-server
/plugin install quantumbpm@quantumbpm
```

Without the server the skills still write the models and their test
scenarios, and say that they are unverified. The plugin's test cases are in
`evals/`, for `claude plugin eval`.

## Tools

| Tool | What it does |
|---|---|
| `feel_eval` | Evaluate a FEEL expression against a set of variables. |
| `feel_builtins` | Look up built-in functions by name or by what they do. |
| `dmn_validate` | Parse a model, report what it contains and its structural findings. |
| `dmn_evaluate` | Evaluate a decision or decision service against test inputs. |
| `dmn_test` | Run a batch of cases against decisions and return a pass or fail table. |
| `dmn_get_element` | Read one element out of a large model. |
| `dmn_examples` | Runnable models for each kind of decision logic. |
| `bpmn_validate` | Parse a BPMN model and report every validation issue with its element id. |
| `bpmn_dry_run` | Run a process on a virtual clock and return the path it took. |
| `docs_tree`, `docs_read`, `docs_search` | Read the documentation this release shipped with. |

## Connected to a deployment

Set `QUANTUMBPM_URL` to the API root of a QuantumBPM deployment, and
`QUANTUMBPM_TOKEN` when it needs one, to also read deployed models, instances,
their history and incidents. The
[devserver](https://quantumbpm.com/docs/general/getting-started/local-development)
is a free local deployment that needs no sign-up.
