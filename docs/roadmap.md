# Pbody development roadmap

Pbody is an unaudited source-review candidate. Public source review is distinct from approval to offer a public mainnet wallet service.

## Source review and validation

- Preserve deterministic builds, dependency pins, license notices and corresponding source.
- Accept reproducible bug reports with disposable fixtures and simulated node responses.
- Review privacy, transaction correctness, session isolation, dependency integrity and recovery behavior.
- Complete independent security review and address findings before production approval.

## Controlled testing

- Validate confirmation, pending accounting, replacements, conflicts, reorgs, restart recovery and backup restoration.
- Review fee/coin selection, change discovery and operational limits.
- Test multi-user isolation, resource limits, network boundaries and failure recovery.
- Establish release authentication, monitoring, incident response and tested rollback.

## Future work

- Evaluate usability and optional security improvements, contact/payment workflows and communication features.
- Evaluate protocol and additional integrations separately after security, compatibility and adoption review.
- Keep unsupported payment modes disabled until separately verified.

No dates, funding commitments or production security guarantees are implied. See RELEASE-GATES.md and THREAT-MODEL.md for the current evidence and unresolved risks.
