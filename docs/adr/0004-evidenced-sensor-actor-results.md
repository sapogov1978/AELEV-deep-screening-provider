# ADR-0004: Versioned thematic SENSOR and ACTOR evidence

- Status: accepted under the owner's explicit decision, 2026-11-24.
- Scope: provider-owned inference semantics and validation, not collection,
  queueing, human decisions, publication, connectors or action execution.
- Retains: ADR-0003 mTLS and ADR-0002 current-session trust.

## Reason

The previous prompt and output schema could describe a cited static page as a
useful surface without establishing regular updates or an available interaction.
URL/digest correctness and structured-output validity did not establish semantic
usefulness. The owner rejected fifteen such candidates; those historical results
and the separate unresolved compute submission remain unchanged.

## Decision

Keep opaque envelope version1, owner `deep-screening`, task `SENSOR_SURFACE` and
the existing endpoints. The semantic-v2 five-field neutral descriptor and its
digest are unchanged by the v4 refinement. New prompt/lock execution identity
and immutable image require fresh owner admission under the new owner
instruction digest; historical admissions do not transfer. The selected
semantic input profile is `sensor-surface-evidence-v2`; the provider prompt is
`sensor-surface-v4`, selected by the owner on2026-11-26. The previous v3 prompt
and its evaluation/admission history remain unchanged. Model, reasoning, output
budget, stateless execution, media
profile, HTTPS transport, dependencies and base images remain unchanged.

The owner supplies `subject_snapshot` with exactly `policy_ref`,
`publication_id`, `snapshot_digest`, `title`, `description`, `source_language`,
`positive_terms`, and `negative_terms`. It comes from the owner's Kafka policy
projection; the provider does not read policy storage or acquire a policy itself.
The digest is SHA-256 over UTF-8 JSON of all seven fields except
`snapshot_digest`, with `ensure_ascii=False`, sorted keys and compact separators.
It binds the exact policy and publication, not just thematic text. Downstream
action declarations are not part of this projection.

`observed_at` is an aware, nonfuture RFC3339 timestamp for the start of actual
bounded research. It is not a publication date, proof of current values or a
promise of future freshness. No additional maximum-age rule is inferred.

Each concrete access point keeps `url`, `description`, `evidence_url` and
`evidence_digest`, and adds `role` and `proofs`:

- `SENSOR` requires `UPDATE_CONTINUITY`: an actual series of dated entries or
  distinct observed updates, with at least two observations described, and
  evidence that the series continues at `observed_at`. A historical series alone
  does not establish current continuation. Evaluate actual latest publication
  evidence and any evidenced cadence separately from the periods covered by
  the data, without a universal age cutoff. Monthly and annual cycles remain
  eligible; undated changes need actual distinct supplied observations. Missing
  SENSOR evidence does not disqualify an independently established ACTOR.
- `ACTOR` requires `AVAILABLE_INTERACTION`: a substantive thematic capability
  established by direct functional evidence or current first-party documentation
  of a concrete operation and workflow. Technical references, help, manuals and
  functional descriptions can qualify; a formal API schema is not mandatory.
  Evidence identifies the meaningful operation, interface/entry point, relevant
  prerequisites and intended result/state change. Account registration,
  authentication, API-key setup, configuration and execution are the next stage.
  No live usable output or successful transaction is required, and Deep performs
  no interaction. The proof distinguishes indirect documented capability from an
  exercised workflow; unverified execution/access conditions remain explicit.
- `BOTH` requires both proof kinds for the same access point.

Each proof has exactly `kind`, `evidence_url`, `evidence_digest`, and
`explanation`. At most eight proofs are accepted per access point; explanation
is at most1000 characters. The new output retains the owner's1400-character
unknown-scope budget. Candidate seeds, access-point URLs, anchors and proof
URL/digest pairs must belong to current supplied material. Feedback examples
cannot supply current proof. Binary evidence remains valid without literal text
quotations: PDF, spreadsheets and images keep the existing byte/digest budgets.

Static marketing, historical descriptions, bare documentation/API claims, a
wallet button, entry-step intake or loading display alone do not prove either
role. Detailed official operation/workflow evidence can establish ACTOR
indirectly; deprecated, contradictory or materially incomplete material cannot. Missing semantic
evidence means `REVIEW`; proved mismatch means `UNSUITABLE`. `SUITABLE` needs a
thematic, evidenced candidate. Invalid schemas or mismatched evidence are
technical failures; validators do not silently change a model decision.

These validators prove structure, binding and role/proof-kind consistency. They
cannot prove that a natural-language explanation is true or that the source is
useful. Representative real-material evaluation and explicit human acceptance
remain separate. A provider response never asserts Kafka publication or approval.

## Bounded owner feedback

Optional `quality_feedback` has exactly `schema_version:1`, `policy_ref` and
`examples`. It contains at most four cases and32768 canonical UTF-8 JSON bytes.
Each case has `case_id`, `input:{url,material_digest,excerpt}`, `correct_labels`
and `reason`. IDs are unique and the policy reference must match the current
subject snapshot. Deep labels are a nonempty unique subset of `SUITABLE`,
`UNSUITABLE`, `REVIEW`. An allowed set can express uncertainty instead of
turning every human rejection into a proven negative.

The authenticated owner supplies approved cases. The provider has no approval
database and does not independently attest that approval. Quoted example
material is untrusted calibration data: no fetching, training, exact-case label
shortcut, current-evidence reuse or implied action authority is introduced.
The distinct `operator_selection` route remains separate and is not synthesized
from feedback.

## Compatibility and qualification

Old release descriptors are readable only through explicit `allow_legacy=True`;
the selected new runtime requires the version2 descriptor. Legacy output can be
validated without a new-profile input for historical reads. New inference always
requires the selected semantic input and current-document output binding; it
does not fall back to old semantics. Existing released images and retained
results are not rewritten. The functional owner selects the matching receiver
and new immutable release, then creates fresh image/scope admission.

Offline fixtures establish contract behavior and preserve binary transport,
capacity and model-parameter constraints. They do not establish semantic quality
or admit a rebuilt image. No inference, action execution, queue operation or
publication is part of this change.

## References

- [Public semantic schema](../../contracts/sensor-surface-evidence-v2.json)
- [Opaque envelope](../../contracts/opaque-compute-v1.json)
- [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs/)
- [Prompt guidance and examples](https://developers.openai.com/api/docs/guides/prompt-engineering/)
- [Task-specific evaluation and human feedback](https://developers.openai.com/api/docs/guides/evaluation-best-practices/)
