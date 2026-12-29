# Contributing (draft)

Pbody prioritizes functionality, security and faithful PCoin behavior.
Use the mock tests and disposable fixtures. Do not test real funds or
public infrastructure for a submitted reproduction.

1. Identify expected industry-standard behavior or PCoin requirements.
2. Add a failing regression test or minimal reproduction.
3. Preserve client-side keys, encrypted backup compatibility, explicit
   payment approval and exact transaction-intent checks.
4. Run the offline review tests. Report limitations and coverage.
5. Do not introduce unreviewed dependencies, unsupported address types,
   public deployment changes or unrelated features.
6. Report security defects privately as stated in SECURITY.md.

Original Pbody code is planned for AGPL-3.0-only. Normal feedback and
security reports do not assign copyright. Do not merge external code
contributions until the maintainer confirms provenance and contribution
terms. Future separate commercial licensing may require express rights
from contributors; no broader license or assignment is implied here.
See LICENSING-AND-SOURCE.md.
