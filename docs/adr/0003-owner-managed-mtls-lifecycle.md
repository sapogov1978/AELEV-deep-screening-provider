# ADR-0003: Owner-managed mTLS certificate lifecycle

- Status: accepted under the owner's explicit decision of 2026-11-24.
- Projects DRP-ADR-0016 and the existing ADR-0166 certificate lifecycle contract.
- Supersedes ADR-0001's delivery mechanism; ADR-0002's session-trust checks remain.

## Decision

Use `pem-files-v1` in every environment, with the existing immutable five-field
`identity.json` policy. Each role has its own key and exact allowed peer URI.
The `spiffe://` URI remains a logical principal; it requires no identity agent.
The server reads `server.crt`, `server.key` and `client-ca.crt`; a client reads
`client.crt`, `client.key` and `ca.crt`. Directory mounts are read-only and minimal.
Issuer keys, other roles' keys, sockets and issuer state are never mounted.

`AELEV_PROVIDER_CERTIFICATE_LIFECYCLE_CONFIG` is a required absolute path to a
trusted read-only JSON file with exactly `consumer_owner`, `report` and
`certificates`. `report` is an absolute path; `certificates` maps declared IDs to
absolute public leaf paths and must include the role's actual own leaf. Paths
and IDs belong to the installation; no global filename, ID or catalog is inferred.
Settings bytes are immutable during a process lifetime, like the identity policy.

The receiver reuses the existing public report, owner
`telemetry-certificate-renewal`, schema1. It requires matching consumer_owner,
ready and renewal_healthy, a complete unique healthy declared ID set, actual
leaf hashes/expiry, checked_at no older than180 seconds, and finite nonfuture
last_success_at. There is no second180-second last_success age rule. Leaf and CA
expiry values require more than30 days of runway. The report is refreshed by the
existing owner renewal mechanism and published after atomic leaf delivery.
Missing, negative, stale, foreign or byte-inconsistent evidence blocks use.

The public full-set gate uses the same pinned CPython certificate decoder as
ADR-0166. It does not introduce an ASN.1 parser, library, issuer or network call.
This amends ADR-0001's all-public-SSL-API claim only for public report leaf expiry
comparison. Own key/chain/EKU validation continues through public MemoryBIO TLS.
TLS1.2+, strict CA validation, exact own/peer URI, key matching and dates remain.
Every dispatch checks current material and the actual handshake context; renewal
or trust replacement blocks further use of an old session before inference.
Refreshing a healthy report alone does not replace an unchanged TLS context.
Already dispatched inference retains its original deadline.

Local/test issuance uses the existing explicit owner operator. Production needs
an approved external issuer and owner deployment/admission evidence; enabling
the PEM receiver does not admit a local CA, issuer keys or user LaunchAgent in
production. Automation and hot-reload evidence remain mandatory. No token/OAuth
mechanism, dependency, model, prompt, opaque request/response or queue changes.

## Validation and release

Real TLS tests use only ephemeral certificates and a counting application. They
exercise exact/foreign/anonymous peers, key mismatch, leaf/CA renewal, withdrawal,
stale and wrong full-set reports, immutable settings and existing-session trust.
They make no provider request and do not admit a production issuer or image.
Changed source requires fresh security review and a new immutable image;
historical release/quality receipts retain their original scope.

## References

- [Python3.13 SSL](https://docs.python.org/3.13/library/ssl.html)
- [Owner delivery](https://github.com/sapogov1978/AELEV-platform-infrastructure/blob/main/CERTIFICATE_DELIVERY.md)
- [ADR-0002](0002-session-trust-lifecycle.md)
