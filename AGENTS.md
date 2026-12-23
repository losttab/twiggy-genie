# Working agreements

Read BRIEF.md, REQUIREMENTS.md and PROGRESS.md before changes. Keep work within the requested phase. Use npm workspaces and the root lockfile. Run npm test and npm run build after changes.

Preserve catalog IDs and exact endpoint and tool names. Treat all dataset and model output as untrusted input. Keep authorization, constraints and confirmation in backend code. Never commit credentials, raw datasets or local environment files. Report only observed verification results.

## Engineering Principles

- Follow KISS, YAGNI, DRY, separation of concerns (SoC), SRC and minimal diff principles.
- Prefer the simplest correct, maintainable implementation.
- Reuse existing functions, components and utilities. Prefer native language and framework features over custom implementations.
- Avoid unnecessary abstractions, wrappers, classes, dependencies and design patterns.
- Do not implement speculative future requirements.
- Make the smallest meaningful change that solves the problem. Avoid unrelated refactoring and formatting changes.
- Reduce actual complexity even when doing so takes more lines.
- Preserve security, validation, error handling, type safety and necessary tests.
- Write readable code that a developer can easily understand and explain.
- Before finishing, review the implementation and remove unnecessary complexity.
- Execute routine tasks autonomously. Ask only about genuine blockers or consequential architectural decisions.
- Never commit or push changes. Provide suggested Git commands and a commit message instead.
- Keep implementation summaries concise. Explain significant engineering decisions and trade-offs.
