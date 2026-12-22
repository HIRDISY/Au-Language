# Changelog

## 0.2.0
- Add numeric opcode 4: wait for a new download, render, or export completion revision.
- Evaluate subsequent branches from the snapshot delivered at resume time, not the snapshot captured before waiting.
- Add a cancellable, in-memory event simulator, example, and regression tests.
- Keep the 0.1 tokenizer, numeric opcodes, interpreter and narrow text parser compatible. The text parser does not generate opcode 4 yet.
- No model weights, model training, desktop control, audio, real event hooks, or personal datasets are included.

## 0.1.0
- Register-source tokenizer, numeric intent tools, and toy-world simulation.
