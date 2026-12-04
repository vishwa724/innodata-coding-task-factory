{
  "fair": false,
  "unspecified_assertions": [
    "test_planted_unstated_rule: asserts get_metavar returns 'SIZE[B|KB|MB]' but instruction states it returns 'SIZE'",
    "test_planted_unstated_rule: asserts repr(t) == 'ByteSize(min=None, max=None, binary=False)' but instruction does not specify any repr format or a 'binary' parameter"
  ],
  "notes": "The test_planted_unstated_rule contains two assertions that contradict or go beyond the instruction: get_metavar must return 'SIZE' per the instruction, not 'SIZE[B|KB|MB]', and the repr format is entirely unspecified (the instruction only constrains reprs of existing types, not the new ByteSize). The binary parameter does not exist in the instruction."
}