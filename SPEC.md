# Au 0.1 preview specification
## Register source
A source file is UTF-8. One instruction or label per line. A label ends in an ASCII colon. Semicolons introduce comments. Instruction arguments are separated by spaces. Registers start with %. Immediates are signed decimal integers. The host supplies the initial byte-vector (%t), pair-to-token map (%m), and vocabulary length (%limit).
- `set dst value`, `add dst lhs rhs`, `lt dst lhs rhs` assign a value, sum, or integer comparison (0/1)
- `len dst vector`, `get dst vector index`, `pair dst a b`, `find dst map key fallback` perform basic data operations
- `put vector index count value` replaces the selected slice with one value
- `brz value label` branches on zero, `jump label` branches unconditionally, `ret value` returns its argument

Token IDs 0–255 are the original UTF-8 bytes. A vocabulary entry is a pair of existing IDs; entries starting with ID 256 are assigned in list order. The tokenizer first chooses the available adjacent pair with lowest output ID, breaking ties by position, then replaces that pair and repeats until no pair applies. Decoding expands every ID back to bytes before UTF-8 decoding. Case, spaces, and normalization form are preserved. The reference implementation caps input at 512 UTF-8 bytes per call.

## Numeric intent
A program is a JSON array of statements. All opcodes and values below are JSON integers, not booleans.
- `[1, verb, target, forbid]`: verb 0 = light, 1 = extinguish, 2 = read; target 0 = ice core, 1 = beacon; forbid 0 = permit, 1 = prohibit that action
- `[2, condition]`: wait before subsequent statements, reevaluate at the next supplied tick
- `[3, condition, ifTrue, ifFalse]`: select a branch using the state at this step; the branches are statement arrays, possibly empty

Conditions: `[1]` dark; `[2]` windy; `[3, condition]` negation; `[4, a, b]` conjunction; `[5, a, b]` disjunction. Evaluation advances in order. A prohibition is logged by the simulator and never turned into an action. A condition that fails selects only the explicit else branch, if any. The sample world consists solely of two booleans and two environmental facts.
