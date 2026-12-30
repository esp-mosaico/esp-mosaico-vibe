# Peripheral evidence

Compare the active board, slot, compile options and driver calls. Trace each
input and output independently. Include local patches and any approved remapping.
If behavior is unchanged, record the reasoning with `--unchanged`. Otherwise
store these UTF-8 JSON inputs outside the source repository. The values below
are illustrative. Use unique case IDs and identical units for comparisons.

BASELINE records source expectations before migration:

```json
{"bsp":"source revision, board and options","cases":{
  "left/read":{"source":"board.c sensor init","expected":"bus=1 addr=0x48"},
  "left/output":{"source":"board.c status output","expected":"channel=2 active=low"}
}}
```

RESULTS records actual target routing. For each case supply a host observation
or explain what remains pending:

```json
{"diff":"checked target board settings and active branches","cases":{
  "left/read":{"target":"sensor.c open","actual":"bus=1 addr=0x48"},
  "left/output":{"target":"output.c polarity","actual":"channel=2 active=low","pending":"Device-only driver. Trigger and observe the output on hardware."}
}}
```

HOST_RESULTS comes only from a successful run. Retain the command, tests and logs:

```json
{"command":"python tests/read_bus.py --json","observed":{"left/read":"bus=1 addr=0x48"}}
```

Use the [delivery commands](automation.md). The checker compares submitted
values and does not execute the JSON command or discover omitted hardware paths.
For authorized device checks record the actual board, physical action, expected
and observed behavior. Static or host checks cannot prove brightness, audio
quality or physical motion.
