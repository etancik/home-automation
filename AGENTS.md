# House Home Assistant

- Start with `git status --short --branch` and fetch the relevant refs from `origin`. Keep existing working-tree edits. Resume a pull request from its current head in a separate branch or worktree when the existing checkout has unrelated changes.
- On the `ha-config-house` line, the deployable configuration is at the repository root. Read [packages/README.md](packages/README.md) for package responsibilities, naming, and entity ID migrations.
- Use the repository skill at [.agents/skills/home-assistant-gitops/SKILL.md](.agents/skills/home-assistant-gitops/SKILL.md) and the [house workflow](README.md) for review, validation, and deployment.
- Run `python tests/validate_house.py` for configuration changes. GitHub Actions uses the same command. Review the diff for secrets before staging and keep commit signing enabled.
- Work through a PR targeting `ha-config-house`. Git Pull can apply a merge or direct push to that branch and restart the house. Treat merge, direct push to production, and live HA writes as deployment actions that require user authorization.
- For a handoff, record the PR branch, validation results, and remaining live checks in the PR. Verify deployed state independently of the merge and report physical checks only after observing them.
