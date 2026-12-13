<h1 align="center">Jamf Compliance Bridge</h1>

<p align="center">Jamf knows which Macs are healthy. Your identity provider decides who gets in. This connects the two.</p>

<p align="center"><a href="https://github.com/IDavenportWA/jamf-compliance-bridge/actions/workflows/test.yml"><img src="https://github.com/IDavenportWA/jamf-compliance-bridge/actions/workflows/test.yml/badge.svg" alt="Tests"></a> <a href="https://github.com/IDavenportWA/jamf-compliance-bridge/releases/latest"><img src="https://img.shields.io/github/v/release/IDavenportWA/jamf-compliance-bridge?label=latest&color=61D1CB" alt="Latest release"></a> <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/changelog-CHANGELOG.md-555" alt="Changelog"></a> <img src="https://img.shields.io/badge/python-3.9%2B-555" alt="Python 3.9+"> <img src="https://img.shields.io/badge/default-dry%20run-555" alt="Dry run by default"></p>

**Gate app access on device compliance: sync Jamf Pro smart-group membership into Okta and Microsoft Entra ID groups, so only users whose Macs are compliant keep access.**

Point an Okta authentication policy or an Entra Conditional Access policy at the synced group. Each run reads the compliant Macs from Jamf, maps them to their users, and makes the identity group match: newly compliant users are added, and users whose Macs fell out of compliance are removed. It works with either provider, does a **dry run by default**, and is safe to run on a schedule.

**Download:** the [latest release](https://github.com/IDavenportWA/jamf-compliance-bridge/releases/latest). What changed in each version is in the [changelog](CHANGELOG.md).

```text
   Jamf smart group                 reconcile                    identity group              access policy
  "Compliant - macOS"   ───────────────────────────▶   Okta "macOS-Compliant"   ───▶   Okta authentication policy
   (FileVault on, OS     device → user email,           Entra "macOS-Compliant"  ───▶   Entra Conditional Access
    current, checked in)  adds and removes, dry run
```

---

## Where this fits

Jamf ships native connectors (the Intune and Entra device compliance partner integration, and Okta device assurance). Use them when they fit. This bridge is for the cases they don't cover:

| You need | Why the bridge helps |
|---|---|
| One Jamf compliance signal across **several** identity providers | The same smart group can drive an Okta group and an Entra group at once |
| Compliance defined by **your own** smart-group logic | Any smart group works, not only the connector's built-in checks |
| No Intune connector in your environment | It talks to the Jamf, Okta and Graph APIs directly |
| Changes you can review | The mapping is a file in version control, not a toggle hidden in a console |

## How it works

1. **Read:** resolve a Jamf smart computer group to its member Macs, then map each Mac to its assigned user's email from Jamf inventory.
2. **Compare:** pull the current members of the target Okta or Entra group.
3. **Reconcile:** work out the adds and removes that make the group match, and with `--apply`, make them. Running it twice changes nothing the second time.

A mapping file ties Jamf groups to identity groups:

```yaml
mappings:
  - jamf_smart_group: "Compliant - macOS"      # name or numeric id
    provider: okta
    idp_group_id: "00g1abcdEXAMPLEokta"
  - jamf_smart_group: "Compliant - macOS"
    provider: entra
    idp_group_id: "11111111-2222-3333-4444-555555555555"
```

## Usage

```bash
python sync.py --config mapping.yml                    # dry run: prints what would change
python sync.py --config mapping.yml --apply            # make the changes
python sync.py --config mapping.yml --provider okta    # one provider only
```

Dry-run output (example group IDs):

```text
[okta]  group 00g1abcd...: Would change +3 / -1
[entra] group 11111111...: Would change +3 / -1

Dry run complete. Re-run with --apply to write these changes.
```

## Safe by design

| | |
|---|---|
| **Dry run by default** | Nothing is written unless you pass `--apply`. |
| **Empty-set guard** | If Jamf returns zero compliant Macs (an API hiccup, a broken smart group), the bridge won't empty the group and lock everyone out. It skips that group instead. Override on purpose with `--allow-empty`. |
| **Credentials per provider** | An Okta-only run never needs Entra secrets, and the other way round. Nothing is hardcoded; credentials load from the environment or `.env`. |
| **Tested reconcile logic** | The diff-and-apply engine, empty-set guard included, has unit tests against an in-memory provider: no network, no credentials. |

## Setup

1. **Jamf:** create an API Role and Client (Settings > API Roles and Clients) with read access to computers and smart computer groups.
2. **Okta:** an SSWS API token from a service account allowed to manage group membership.
3. **Entra:** an app registration with the `GroupMember.ReadWrite.All` and `User.Read.All` application permissions, admin-consented.
4. **Install and configure:**

   ```bash
   git clone https://github.com/IDavenportWA/jamf-compliance-bridge.git
   cd jamf-compliance-bridge
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env                          # credentials for the providers you use
   cp examples/mapping.example.yml mapping.yml   # edit the group ids
   ```

5. **Dry run first**, check the diff, then `--apply`. In production, run it on a schedule (cron, a CI job or a scheduled function).

## Design notes

- **[`bridge/providers/base.py`](bridge/providers/base.py)** defines a small `IdentityProvider` interface; Okta and Entra are two implementations. Adding Ping, JumpCloud or Google is one more subclass, and the reconcile engine doesn't change.
- **[`bridge/reconcile.py`](bridge/reconcile.py)** works with any provider and does the set math plus the safety guard. It's covered by offline unit tests.
- Email is the join key between Jamf inventory and the directory, so Jamf needs user and email filled in (through LDAP, SSO or an enrollment prompt).
- **No Python to host?** [docs/okta-workflows](docs/okta-workflows) builds the same reconcile as a no-code Okta Workflow: same inputs, same set math, same empty-set guard.

## Tests

```bash
python -m unittest discover -s tests -v
```

Covers the reconcile engine, including the empty-set guard that stops a failed Jamf read from emptying an identity group. CI runs them on Python 3.10 and 3.12 on every push.

## Requirements

- Python 3.9+
- Jamf Pro, plus Okta and/or Entra ID with the access above

## More Jamf tools

[jamf-toolkit](https://github.com/IDavenportWA/jamf-toolkit) (home of A.S.H., Agent Self-Heal) and [jamf-fleet-reports](https://github.com/IDavenportWA/jamf-fleet-reports) (read-only compliance, stale-device and drift reports).

## License

MIT, see [LICENSE](LICENSE).

## Author

**Isaac Davenport**, IT Systems Engineer specializing in macOS fleet management and IAM
[isaacdavenportwa.dev](https://www.isaacdavenportwa.dev) · [LinkedIn](https://www.linkedin.com/in/isaacdavenportwa)
