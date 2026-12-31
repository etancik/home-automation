# House Home Assistant

This is the deployment tree for the house. Home Assistant's Git Pull add-on follows `ha-config-house`, validates pulled configuration and can restart Core. [Package map and naming rules](packages/README.md).

## Continue on another PC

Install Git, Python 3.10+ and Docker with a running Linux container engine. Configure repository access and the existing signed-commit workflow on the new machine. For a fresh house checkout, select the deployment branch explicitly.

```sh
git clone --branch ha-config-house https://github.com/etancik/home-automation.git
cd home-automation
```

For an open PR, fetch the remote refs and check out the PR's head branch from GitHub. Start new house work on a topic branch from the latest `origin/ha-config-house`. Keep unrelated edits in their existing checkout. [AGENTS.md](AGENTS.md) and the [repository skill](.agents/skills/home-assistant-gitops/SKILL.md) travel with this checkout.

Keep the handoff in the PR. Record the change, tested commit, validation results, live state already observed, and any UI migration or physical test left to do. Check the current PR head and status before resuming.

## Validate

```sh
python tests/validate_house.py
```

On systems that expose Python 3 as `python3`, use that command name. The runner works from any directory when given the script path. It reads the current working copies of configuration files known to Git. Stage any new configuration files so the runner includes them. It runs the shutter scenarios, then checks a temporary configuration with Docker and the pinned Home Assistant Core version. The version pin is in [the runner](tests/validate_house.py). Update it when the house moves to a different Core version.

The first run needs access to PyPI and GitHub Container Registry. Temporary fixture values supply the required configuration secrets. Local HA tokens, production credentials and the live HA instance are unnecessary for validation. GitHub Actions runs the same command for PRs targeting `ha-config-house`.

## Review and deploy

1. Review the diff for secrets and unrelated changes. Publish the signed topic branch and review a PR targeting `ha-config-house`.
2. With deployment authorization, merge after CI passes. Confirm that Git Pull fetched the merged commit, the configuration check passed, and Core recovered after restart.
3. Check the affected entities and traces. For a UI-to-Git migration, verify replacement automations are loaded and enabled before turning off any legacy UI automations still active.
4. For shutter endpoint changes, test each shutter at its travel limit, wait at least ten seconds, then press the opposite direction once. Check that the STOP trace targets only the shutter still reporting motion at the limit. Check that intermediate positions and brief endpoint reports produce no STOP. Compare the next natural pairing event in House Debug with the Zigbee2MQTT log.

## Read live Home Assistant from Windows

Install PowerShell 7 and 1Password CLI. Use the existing 1Password service account and its dedicated vault. In the examples, replace the item and vault names with the authorized references. Run setup once per Windows user and PC.

```powershell
pwsh -File tools/ha-read.ps1 -Vault '<vault>' -Item '<HA token item>' -Setup
pwsh -File tools/ha-read.ps1 -Vault '<vault>' -Item '<HA token item>' -ApiPath '/api/config'
```

Setup verifies access before saving the service account token under the current Windows user's DPAPI protection in local app data. Subsequent reads fetch the HA token from 1Password at runtime and send a GET request to the house HA. For a service account token rotation, run setup again with the replacement token. Live reads require access to the house network.
