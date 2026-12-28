## Summary
<!-- Concisely describe what changed and why. -->

## Type of Change
- [ ] New feature / enhancement
- [ ] Cross-device compatibility
- [ ] Bug fix
- [ ] Packaging / CI / Release
- [ ] Documentation

## Safety & Multi-Agent Checklist
- [ ] Preserves 4-tier `SafetyPolicyGate`, confirmation tickets, and global kill switch
- [ ] No secrets, API keys, or `.mia/` runtime databases committed
- [ ] Backward compatible with existing Android Companion App & tests
- [ ] Checked for conflicts with active branches / parallel work on `main`

## Verification
```bash
ruff check src tests examples
pytest -v
node --check src/mia/api/static/app.js
node --check src/mia/api/static/sw.js
python -m build
```
