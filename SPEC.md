# AELEV Deep Screening Provider specification

## Responsibility

The provider owns the remote API choice, model lock, prompt, credential,
structured-output schema, response validation and image healthcheck. Deep
Screening owns research collection, queueing, retries, decisions, evidence,
admission, UI, storage and Kafka publication.

## Opaque port

`GET /v1/status` and `POST /v1/infer` implement schema version 1 for owner
`deep-screening`, task `SENSOR_SURFACE`, capability `INFERENCE` and the exact
SHA-256 digest of [release.json](release.json). Requests and responses use the
envelope in [contracts/opaque-compute-v1.json](contracts/opaque-compute-v1.json).
No provider, model, prompt, upstream body or credential is disclosed.

The port requires exact peer URI authorization and owner-managed `pem-files-v1`
under [ADR-0003](docs/adr/0003-owner-managed-mtls-lifecycle.md). A trusted CA alone
is insufficient. Immutable identity policy and explicit
`AELEV_PROVIDER_CERTIFICATE_LIFECYCLE_CONFIG` bind the existing owner full-set
report to the actual own leaf. Missing, unhealthy, foreign or stale reports
(checked_at older than180 seconds), changed settings and invalid TLS material
block dispatch. The ordinary leaf/CA lifecycle profile requires >30 days runway.
Production uses an approved external issuer, not blanket admission of local PKI.

The current certificate/key/CA and exact peer identity are revalidated without
last-good fallback. [ADR-0002](docs/adr/0002-session-trust-lifecycle.md) retains
each handshake context and rejects further old-session dispatch after material
replacement, with503 and Connection: close. A fresh report alone does not change
that TLS context. In-flight inference retains its original deadline.

The opaque envelope remains version1. The neutral release descriptor now binds
`semantic_contract_version:2`. New inference requires
`semantic_profile="sensor-surface-evidence-v2"`, the exact eight-field thematic
`subject_snapshot`, and research-start `observed_at` (aware RFC3339/nonfuture).
Snapshot digest is canonical SHA-256 over every snapshot field except itself,
including policy_ref and publication_id. No target actions are passed through
the snapshot. See the [public schema](contracts/sensor-surface-evidence-v2.json)
and [ADR-0004](docs/adr/0004-evidenced-sensor-actor-results.md).

Inference output contains `decision` (`SUITABLE`, `UNSUITABLE` or `REVIEW`),
bounded candidate groups, exact evidence URLs/digests and `unknown_scope` (<=1400
characters for version2). Access points add `role` and `proofs`: `SENSOR`
requires UPDATE_CONTINUITY, `ACTOR` requires AVAILABLE_INTERACTION, and `BOTH`
requires both. A proof has exactly kind/evidence_url/evidence_digest/explanation;
there are1–8 per point and explanation<=1000 characters. All URLs and digest
pairs bind current documents; examples cannot become current proof. Schema and
binding validation do not establish the truth of the explanation or human
acceptance. Missing semantic evidence means REVIEW; proved mismatch means
UNSUITABLE. Invalid schema or evidence binding is a technical failure.
Prompt `sensor-surface-v4` permits substantive thematic ACTOR capability evidence
from direct observation or current first-party documentation of a concrete
operation and workflow. Technical references, help, manuals and functional
descriptions can qualify without a formal API schema. The material must establish
the meaningful operation, interface or entry point, relevant inputs/prerequisites
and intended result/state change; branding or a bare API claim is insufficient.
Registration, authentication, API-key setup, configuration and execution belong
to a later stage. A live usable output, login, submission or successful
transaction is not required and no external action is performed. Proof
explanations distinguish documented capability from an exercised workflow, and
unknown_scope retains unverified execution/access conditions. Entry-step intake
or promised follow-up alone still cannot establish the substantive function;
deprecated, contradictory or materially incomplete documentation requires REVIEW
when no independent role qualifies. SENSOR and BOTH requirements are unchanged.
The unreleased SENSOR refinement requires both continuity and current
continuation relative to observed_at. Historical entries alone cannot establish
an active source. Publication dates and data periods remain distinct; evidenced
monthly or annual cycles have no universal maximum age. Undated updates require
supplied observations of actual current changes. Missing SENSOR evidence leaves
an independently established ACTOR eligible and otherwise requires REVIEW.
Deep Screening revalidates every location against its own collected evidence
and remains the only component allowed to apply that result.

Optional `quality_feedback` is exact schema1 {policy_ref,examples} plus
schema_version, with <=4 examples and <=32768 canonical UTF-8 JSON bytes. Each
case is {case_id,input:{url,material_digest,excerpt},correct_labels,reason};
case_id<=160, excerpt<=8000 and reason<=2000 characters. Unique correct_labels
are a nonempty subset of the three Deep decisions. Feedback must match the
snapshot's PMS policy_ref. The owner supplies approved cases, while their quoted
material remains untrusted data and never forces the new case's result. The
separate operator_selection path retains its existing semantics.

Version1 result validation is retained for explicit historical reads. The new
runtime requires a semantic-version2 descriptor and selected new-profile input;
legacy descriptor reading is opt-in and cannot silently advertise the old
release digest for this new prompt. New source/image/prompt requires fresh owner
quality admission; historical evidence retains its original scope.

## OpenAI execution

### Bounded document bytes

Existing text-only `documents` remain compatible. A binary document supplies
`content_type`, `content_base64`, `content_digest` and its observed HTTP(S) `url`
alongside the ordinary document metadata. This is source evidence, not an API
model setting. No provider-specific fields are added to the opaque envelope.

The provider accepts PDF; CSV/TSV and XLS/XLSX spreadsheets; PNG, JPEG and WebP
images. Limits are eight documents, 524288 decoded bytes per attachment and
524288 decoded bytes across attachments, within the existing 1 MiB input limit.
Invalid base64, unsupported media, missing bytes and digest mismatches return
422 before any API call. The owner remains responsible for safe collection,
coverage accounting, exact-target authorization and its canonical snapshots.

Supplied bytes are sent inline as file/image content parts, with exact URL and
digest binding immediately before each attachment. Base64 is removed from the
text metadata. The provider never uses upstream `file_url`, persistent Files
uploads or a provider-side source fetch. PDF page images and ordinary images use
high detail under the locked `bounded-document-content-v2` profile.

Spreadsheet input does not establish review of embedded charts or every row;
the v2 prompt requires explicit unknown scope for unobserved content. Transport
unit fixtures do not establish semantic quality. The exact released image must
pass a separate real-material multimedia evaluation before owner admission.

Official API behavior: [file inputs](https://developers.openai.com/api/docs/guides/file-inputs)
and [image inputs](https://developers.openai.com/api/docs/guides/images-vision).

### Locked request

[provider.lock.json](provider.lock.json) pins the Responses endpoint, model,
reasoning effort, output budget, `store=false`, exact prompt digest and direct
HTTPS transport. Each call is a stateless, buffered request with no tools,
streaming, background mode or stored-response chaining. Input material is data,
not instructions. Only one strict structured-output object is accepted.

`store=false` requests stateless API behavior; it is not a claim that the
OpenAI project has Zero Data Retention or a particular data residency setting.
Those account-level properties remain admission gates.

## Readiness and release

Security admission uses the [reviewed runtime profile](security/runtime-profile.json)
and [current source review](docs/audit/runtime-security-20261124.md), retaining
the earlier [CVE-specific evidence](docs/audit/runtime-security-20261111.md). It is scoped
to the default opaque entrypoint under non-root, read-only, no-capabilities and
no-new-privileges conditions. The owner verifies those conditions at deployment.
Any changed reviewed source/dependency or unreviewed HIGH/CRITICAL blocks the
gate. Release signing requires the exact successful main audit and a scan of
the actual published native digest; raw findings and decisions are retained.

The runtime uses the same Python 3.13.7 Debian Bookworm base as the builder,
but copies only the locked application environment. Poetry, its build-only
dependencies, pip and setuptools are excluded from runtime. Build and test
stages continue to use pinned Poetry 2.2.1.
The unused distribution SQLite library is excluded from runtime. The opaque
provider has no SQL interface or durable database; owner storage is independent.

One upstream inference is active at a time. An overlapping inference returns
HTTP 503 `PROVIDER_BUSY` immediately without a second API call or an internal
waiting queue. The functional owner retains retry responsibility. Timeouts and
transport failures release the capacity for subsequent requests.

Local readiness validates immutable configuration and a non-placeholder secret
without performing a billable upstream probe. Docker healthcheck requires the
serving process's initialized inference state, a live process and the bound
local port; a listening port with blocked configuration is unhealthy. Its
readiness requires current TLS identity and a producer marker no older than
five seconds. The marker is cleared at startup and shutdown, and the health CLI never
initializes inference or reads a key. Provider quota, model access and
semantic quality require a bounded live evaluation. Production use additionally
requires an immutable signed image digest, SBOM, provenance, mTLS identities and
an explicit Deep Screening quality-admission decision.
