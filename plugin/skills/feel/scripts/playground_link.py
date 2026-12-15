#!/usr/bin/env python3
"""Print a FEEL playground link that opens with the given expressions and variables.

    python3 playground_link.py 'sum(prices)' 'count(prices)' --vars '{"prices": [10, 20]}'

Each expression argument becomes its own entry in the playground, which shows
every entry's result separately. One expression may span several lines, but a
blank line inside it would split it in two. Variables are a JSON object; the
playground lists them in its variables panel, where the user can change them.

Standard library only, and no network access: the link carries everything in
its query string, so nothing is sent anywhere until someone opens it.
"""

import argparse
import base64
import json
import sys
import urllib.parse

PLAYGROUND_URL = "https://feel-playground.quantumbpm.com/"


def playground_link(expressions, variables):
    state = json.dumps(
        {
            "expression": "\n\n".join(e.strip() for e in expressions),
            "environment": json.dumps(variables, indent=2),
        }
    )
    # json.dumps escapes every non-ASCII character as \uXXXX, which keeps the
    # payload within what the page's atob() can decode.
    data = base64.b64encode(state.encode("ascii")).decode("ascii")
    return PLAYGROUND_URL + "?data=" + urllib.parse.quote(data, safe="")


def main():
    parser = argparse.ArgumentParser(description="Print a FEEL playground link.")
    parser.add_argument("expressions", nargs="+", help="FEEL expressions, one entry each")
    parser.add_argument("--vars", default="{}", help='variables as a JSON object, e.g. {"age": 42}')
    args = parser.parse_args()

    try:
        variables = json.loads(args.vars)
    except json.JSONDecodeError as err:
        sys.exit(f"--vars is not valid JSON: {err}")
    if not isinstance(variables, dict):
        sys.exit("--vars must be a JSON object")

    print(playground_link(args.expressions, variables))


if __name__ == "__main__":
    main()
