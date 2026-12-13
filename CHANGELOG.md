# Changelog

All notable changes to jamf-compliance-bridge. Versions follow [Semantic Versioning](https://semver.org): a patch release (1.0.**1**) only fixes things, a minor release (1.**1**.0) adds a provider or option without changing existing ones, and a major release (**2**.0.0) needs a change to your mapping file or command line.

Each version is a tag (`v1.0.0`) and a [GitHub release](https://github.com/IDavenportWA/jamf-compliance-bridge/releases).

## [Unreleased]

## [1.0.0] - 2026-12-13

First versioned release.

### Added

- **Sync Jamf compliance into identity groups:** resolves a Jamf smart group to its devices and their users' emails, compares with an Okta or Microsoft Entra ID group, and adds or removes members to match.
- **Okta and Entra providers** behind one small `IdentityProvider` interface, so another IdP is one more subclass. One Jamf group can drive both at once.
- **Mapping file** (`examples/mapping.example.yml`) tying Jamf smart groups to IdP groups, by name or ID.
- **Safety:** dry run by default (`--apply` to write), and an empty-set guard that refuses to empty a group when Jamf returns no compliant devices (`--allow-empty` to override). `--provider` limits a run to one IdP; each provider only needs its own credentials.
- **Okta Workflows version** of the same reconcile contract, for teams with no Python to host ([docs/okta-workflows](docs/okta-workflows)).
- `--version` prints the version.
- Offline unit tests for the reconcile engine and the empty-set guard, run in CI.

[Unreleased]: https://github.com/IDavenportWA/jamf-compliance-bridge/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/IDavenportWA/jamf-compliance-bridge/releases/tag/v1.0.0
