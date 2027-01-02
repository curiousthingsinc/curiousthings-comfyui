"""Stands in for zymogen-cli: fake_cli.py <fixture.json> <record.json> <the CLI's own arguments...>

Prints the fixture's envelope, indented as the real CLI prints it, exits with its exit code, and
writes the arguments and stdin it was given to the record file for the test to read.
"""

import json
import sys

fixture_path, record_path, *args = sys.argv[1:]
with open(fixture_path, encoding="utf-8") as f:
    fixture = json.load(f)

sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")

with open(record_path, "w", encoding="utf-8") as f:
    json.dump({"args": args, "stdin": sys.stdin.read()}, f)

print(json.dumps(fixture["envelope"], indent=2, ensure_ascii=False))
sys.exit(fixture["exitCode"])
