# The same bridge, built as an Okta Workflow

`sync.py` is the version of this bridge you run from CI. This folder documents the
**same reconcile contract built as a no-code Okta Workflow** — same inputs, same set
math, same empty-set guard, no Python and no runner to host.

Two implementations of one contract is the point. The Python tool is what you reach
for when the logic belongs in version control next to your other config-as-code. The
Workflow is what you reach for when the people who own the process are IAM admins
rather than engineers, and the org already pays for Workflows.

![Data flow](./flow-diagram.svg)

Workflows executes the fourteen cards in a line; the diagram above shows the *data*
flow, which is two independent read chains converging on the reconcile cards.

---

## The contract, in both languages

| `jamf-compliance-bridge` (Python) | Okta Workflows cards |
|---|---|
| `ComplianceReader.compliant_emails()` | `Compose` → `JSON Parse` → `Object Get "results"` → `List Pluck "userAndLocation.email"` |
| `OktaProvider.get_group_members()` | `Compose` → `JSON Parse` → `Object Get "members"` → `List Pluck "profile.email"` |
| `to_add = compliant - current` | `List Difference (list1=compliant, list2=current)` |
| `to_remove = current - compliant` | `List Difference (list1=current, list2=compliant)` |
| empty-set guard | `List Length` ×2 → `Branching If/Else` |
| `--apply` / `--allow-empty` | `apply` / `allow_empty` booleans on the API Endpoint trigger |

The heart of `bridge/reconcile.py` is two lines of set arithmetic wrapped in a guard.
Okta Workflows ships `List > Difference` as a native card, so the port is a
near-literal translation rather than a re-implementation — which is most of why this
was worth building twice.

---

## Trigger

The flow is an **API Endpoint** (secured with a client token), so it takes the same
four arguments the CLI does:

| Body field | Type | Mirrors |
|---|---|---|
| `jamf_smart_group` | text | positional smart-group name or id |
| `okta_group_id` | text | `idp_group_id` in `mapping.yml` |
| `apply` | true/false | `--apply` — **defaults to false**, dry-run |
| `allow_empty` | true/false | `--allow-empty` |

Dry-run stays the default in both implementations. Nothing is written unless `apply`
is explicitly true.

![Flow canvas](./01-canvas-jamf-read.png)

---

## Run 1 — a normal reconcile

Jamf reports five compliant Macs; the Okta group currently holds four members, one of
whom no longer has a compliant device.

```
Jamf "Compliant - macOS"     Okta group 00g8mac0s...
  lindsay.weir                 lindsay.weir
  sam.weir                     sam.weir
  daniel.desario               daniel.desario
  nick.andopolis               kim.kelly
  bill.haverchuck
```

The two `Difference` cards produce exactly what `reconcile()` would:

- **to_add** → `nick.andopolis@…`, `bill.haverchuck@…`
- **to_remove** → `kim.kelly@…`
- compliant count **5**, current count **4**
- guard condition `5 == 0` → false, so the flow proceeds down the Else branch

Equivalent to `[okta] group 00g8mac0s...: Would change +2 / -1`. End to end in 98 ms.

![Reconcile run](./02-reconcile-run.png)

---

## Run 2 — the empty-set guard

This is the failure mode the Python tool calls out in its Safety section, and the one
worth showing: **Jamf returns zero compliant devices.** A broken smart group, an
expired API role, a Jamf outage — the naive reconcile would compute
`to_remove = all four members` and revoke everyone's access.

A second flow, *Reconcile Jamf Compliance to Okta Group — Empty-Set Guard Demo*, is
identical except its simulated Jamf read returns `{"totalCount":0,"results":[]}`:

- compliant count **0**, current count **4**
- guard condition `0 == 0` → **true**, so the flow takes the guard branch and makes
  no changes

![Empty-set guard](./03-empty-set-guard.png)

The `allow_empty` flag is the deliberate override, same as `--allow-empty`.

---

## Execution history

Both flows run with *Save all data* enabled, so every card's inputs and outputs are
inspectable per execution — the Workflows equivalent of the Python tool's dry-run
output, and considerably better for auditing after the fact.

![Execution history](./04-execution-history.png)

---

## What is real here, and what is simulated

Being precise about this, because a demo that overstates itself is worse than no demo:

- **Real:** every card, every mapping, the set arithmetic, the branch condition, the
  trigger contract, and the execution history. Both flows run green end to end.
- **Real:** the user records. They are the actual accounts in the Okta org this was
  built in.
- **Simulated:** the two reads. The Jamf inventory response and the Okta group
  membership response are `Compose` cards holding realistic API payloads, because
  this was built in an Okta Integrator (developer) org with no Jamf tenant behind it
  and no Okta API Services credential wired up.
- **Not built:** the write path. `apply=true` currently changes nothing.

## Going live

The swap is two cards on the read side and two on the write side:

1. **Jamf.** Okta Workflows ships **native Jamf Pro API and Jamf Pro Classic API
   connectors** — no custom HTTP needed. Replace the first `Compose` + `JSON Parse`
   pair with a Jamf Pro card that reads the smart group's members, keeping the
   `Object Get` → `List Pluck` chain intact. Auth is the same API Roles & Clients
   OAuth2 credential `bridge/jamf.py` uses.
2. **Okta.** Create an API Services app with `okta.groups.manage` and
   `okta.users.read`, add it as an Okta connection in Workflows, then replace the
   second `Compose` + `JSON Parse` pair with **Okta → List Group Members**.
3. **Writes.** Behind the Else branch, add `For Each` over `to_add` →
   **Okta → Add User to Group**, and `For Each` over `to_remove` →
   **Okta → Remove User from Group**, both gated on the `apply` flag.
4. **Schedule.** Swap the API Endpoint trigger for a **Schedule** trigger, or keep the
   endpoint and drive it from whatever already orchestrates your fleet jobs.

Because the `Pluck` output is a plain list of email addresses, nothing downstream of
step 1 changes when the Jamf source becomes real.

## Where this sits next to Okta's own template

Okta ships a *Manage Okta Group Membership Based on Profile Attributes* template that
does group reconciliation from Okta profile data. This flow differs in where truth
comes from: **the device, not the directory.** Profile attributes tell you who someone
is; Jamf tells you whether the Mac in their hands is currently healthy. Gating an
authentication policy on the second is the whole point of the bridge.

---

*Built in an Okta Integrator org. Screenshots are unedited.*
