# Contributing to Mia

Thank you for your interest in contributing to **Mia**!

## How to Contribute

1. Fork or clone [`iganga360/mia`](https://github.com/iganga360/mia).
2. Create a feature branch: `git checkout -b feat/your-feature`.
3. Install Python dev tooling and verify tests:
   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   pip install -e ".[dev]"
   ruff check src tests examples
   pytest -v
   node --check src/mia/api/static/app.js
   ```
4. For Android changes (`android/`), run:
   ```bash
   gradle -p android testDebugUnitTest assembleDebug
   ```
5. Open a Pull Request describing the change, tests run, and any safety/permission impact.

## Safety & License

- All contributions must preserve Mia's 4-tier `SafetyPolicyGate`, global kill switch, and local-first privacy guarantees.
- Never commit secrets, tokens, or `.mia/` runtime memory databases.
- By contributing, you agree that your contributions will be licensed under the repository's [MIT License](LICENSE).
