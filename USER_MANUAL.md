# Operator manual

## Secret

Copy `.env.local.example` to `.env.local` and replace the placeholder locally.
Never paste the key into chat or commit the file. Runtime mounts that file
read-only at `/run/secrets/provider/credential.env`; it must contain exactly one
`OPENAI_API_KEY=...` assignment.

The key is exclusive to this provider. It must not be shared with the Advance
Screening or Translation providers.

## Runtime

The image listens on port `18486`. Its read-only TLS root is
`/run/secrets/model-module`. Supply `identity.json` with exactly:

```json
{
  "schema_version": 1,
  "environment": "production",
  "delivery": "pem-files-v1",
  "server_spiffe_id": "spiffe://identity.example/deep-screening/compute/installation",
  "client_spiffe_id": "spiffe://identity.example/deep-screening/control/installation"
}
```

Replace both exact identities with approved owner values. Supply your own
`server.crt`, `server.key` (mode0600) and `client-ca.crt` in the minimal read-only
TLS directory. Neither issuer keys nor another role's private key belongs here.
Use a directory mount so atomic leaf replacement becomes visible.

Set `AELEV_PROVIDER_CERTIFICATE_LIFECYCLE_CONFIG` to the absolute path of a
trusted read-only settings file with exactly this existing schema. These paths
and IDs are example installation declarations, not defaults:

```json
{
  "consumer_owner": "deep-screening-provider",
  "report": "/run/secrets/model-module/declared-maintenance-report.json",
  "certificates": {"serving-leaf": "/run/secrets/model-module/server.crt"}
}
```

The owner supplies the actual report path and complete certificate ID map. The
map must include this receiver's own leaf. Settings and identity policy are
immutable while running. The existing automatic owner renewal task supplies
schema1 `telemetry-certificate-renewal` reports; checked_at must be<=180 seconds
old, last_success_at finite/nonfuture, all declared IDs healthy and exact leaf
hashes/expiry matching. Leaf and CA require >30 days runway. Missing/stale/negative
reports block use; an unchanged PEM file is not evidence of automation.
Local/test uses the existing owner operator; production requires an approved
external issuer and deployment admission. No production local-CA or LaunchAgent
admission is implied. `AELEV_PROVIDER_INSECURE_HTTP=1` remains an explicit local
test override, forbidden by the production image/admission profile.

Leaf/CA material reloads without restarting the provider. A connection
established with replaced material cannot dispatch another request; the worker
must establish a fresh authenticated connection. This does not cancel an
inference that was dispatched before the change. The image initializes its
empty private TLS mount as UID/GID 10001, mode 0700; no root initializer or
shared worker volume is required. Changing policy
or expected identities requires a controlled deployment and renewed owner
admission. The healthcheck requires a live readiness observer, initialized
inference and current identity. See the complete
[identity lifecycle contract](docs/adr/0003-owner-managed-mtls-lifecycle.md).

`python -m aelev_deep_screening_provider verify-config` validates the lock,
prompt and release descriptor without reading a key or using the network.
`print-release-digest` prints the exact digest to place in the owner connection
configuration.

## Admission

### Semantic version2

Select the new neutral release with `semantic_contract_version:2` only after the
functional owner's receiver supports the
[public sensor/actor schema](contracts/sensor-surface-evidence-v2.json).
The opaque envelope stays version1. Supply actual own-Kafka `subject_snapshot`
and research-start `observed_at`, not a placeholder policy, timestamp or digest.
The provider verifies snapshot canonical SHA, current document citations and
typed proof kinds; it does not acquire policy, browse, implement connectors or
perform an interaction. Static claims and unknown functionality should be REVIEW.

If using approved corrections, supply optional `quality_feedback` for the same
PMS policy_ref, <=4 unique cases/32768 canonical UTF-8 JSON bytes. Each case's
`correct_labels` can contain an allowed set such as [UNSUITABLE,REVIEW]. A human
rejection must not automatically be turned into a proven negative. Keep the
original material URL/digest/excerpt and reason; do not add these examples to
current documents merely to make their citations eligible. Feedback is guidance,
not the individual `operator_selection` override.

Review typed explanations against real source material. A working schema and
URL/digest match are not evidence that dates, metrics or interfaces are usable.
Do not count loading placeholders, a wallet button, a bare API claim or a static
promotional page alone as a valid outgoing source. Under prompt v4, current
first-party technical documentation, help, manuals or concrete functional
descriptions can establish a substantive ACTOR operation and workflow indirectly.
The proof names the operation, prerequisites and intended result, without
claiming a tested transaction. Account registration, authentication, API keys,
configuration and execution are deferred to the next stage; their absence alone
is not a missing-capability blocker. Keep unverified access/execution conditions
in unknown_scope. The access-point and proof URLs must still be actual current
collected documents: do not present an unfetched authenticated endpoint as
observed evidence. The owner controls any
explicit human-approval/publication gate; provider output is never confirmation.
Existing results, uncertain submissions and historical release evidence are not
rewritten or retried by this change. Rebuild and qualify the new image/prompt;
do not reuse an admission for the old immutable image.

For multimedia evaluation, collect and retain the source bytes under the
functional owner's budgets, then supply their exact URL, MIME type, base64 and
SHA-256. The provider accepts at most 512 KiB per attachment and 512 KiB total;
the whole input remains bounded to 1 MiB. Rejected media must remain visible as
unknown or blocked scope; do not relabel a text-only projection as image/PDF
understanding. Release v0.2.2 has a separately reviewed seven-case
[real-material evaluation](docs/audit/provider-release-v0.2.2-20261111.md)
and a verified restricted security profile for both native architectures.
Release v0.2.3 adds exact peer authorization and renewable TLS; its two-case
[transport regression](docs/audit/provider-release-v0.2.3-20261111.md) links
the unchanged inference/locks to that seven-case baseline.
It does not close deployed owner-collection or policy-scope admission.

A healthy process proves only local configuration. Before selecting the release
digest in Deep Screening, run representative sensor-surface evals with the exact
image/model/prompt, review evidence-binding failures and record the admission
decision. Changing the model, prompt or execution profile requires a new
provider release and evaluation. Rollback replaces only the provider image and
release digest; it never clears the Deep Screening queue or implies `RESUME`.

The exact [v0.2.4 component report](docs/audit/provider-release-v0.2.4-20261113.md)
records current-session trust admission, both native security gates and one
selected real-material inference. It retains the limited replay scope, prior
corpus availability and remaining owner/identity/physical deployment gates.
