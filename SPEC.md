# Au 0.2 preview specification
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


## Numeric intent extension (0.2)
Opcode `[4,event]` is an event barrier. The event ID is an integer: 0 = download, 1 = render, 2 = export. Boolean values are invalid. The other numeric statements and conditions keep their 0.1 meaning. `validate_v2` applies the same depth and structural limits to the extended format.

An event snapshot contains a vector of three non-negative integer completion revision counters in that order. Counters are cumulative and nondecreasing. A barrier records the current counter when it is entered and pauses. Only an increase of the selected counter on a later tick releases that barrier. An event that was already complete when the barrier was entered, an unrelated event, or a repeated unchanged snapshot does not release it. Adjacent barriers require separate fresh completions. Backward revisions are rejected without executing any step.

The caller supplies current environmental facts on each tick. Conditions following a released barrier are evaluated against that tick's facts; earlier facts do not carry over implicitly. Conditional decisions already made before a barrier are not rerun. The simulator's explicit cancel operation discards every pending step without undoing steps already executed. Cancelled and completed states are terminal.

The reference event simulator is dependency-free and only changes its in-memory toy world. Revisions, facts and cancellation are supplied by the caller; it has no connection to real downloads, desktop applications or an AI model. The 0.1 parser does not produce the new event opcode; authors can supply the extended numeric program directly.
