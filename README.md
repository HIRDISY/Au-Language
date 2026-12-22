# Au Language 0.2
Au is a compact, language-neutral representation for desktop-assistant intent experiments. It is not Obsidian: model weights, model training, and desktop control are not part of this release.

This preview includes two small formats, not a self-hosting general-purpose toolchain:
- `tokenizer.au`: Au register source interpreted by the dependency-free Python VM in `au_vm.py`. The source implements ranked byte-pair merges. The bundled vocabulary was fit on a small, synthetic Chinese, English and mixed-language corpus.
- `au_tools.py`: a Python reference for the numeric intent format, with quote-aware splitting, structural validation, conservative meaning comparison, and Chinese readback. `simulate.py` executes only in-memory toy operations, not desktop commands.

Python 3.8 or later, standard library only:

    python -X utf8 au_vm.py --test "请查看 settings 里的 download 状态"
    python -X utf8 au_tools.py "先查看冰核，然后不要熄灭它"
    python -X utf8 au_tools.py "please 不要 turn off the 灯塔" --candidate wrong-negation.json
    python -X utf8 simulate.py examples/branch.json
    python -X utf8 -m unittest -v

## New in 0.2
`au_events.py` extends the numeric intent format with a fresh-event barrier and an explicit cancellation operation for the in-memory simulator. Conditional branches evaluate the current snapshot after the barrier completes. The 0.1 text parser and simulator remain compatible; opcode 4 is currently authored directly as numeric JSON, not inferred from text.

    python -X utf8 au_events.py examples/event.json

See [CHANGELOG.md](CHANGELOG.md) and SPEC.md for both formats. The verifier recognizes a narrowly defined grammar; an accepted comparison is not a general natural-language proof. No operating system input, audio, screen capture, or network access is implemented here.

## Author and license
Hirdisy · MIT. See [LICENSE](LICENSE).
