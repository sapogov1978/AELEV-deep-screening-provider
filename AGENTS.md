# Repository Instructions

Keep README.md linked to the local documentation map in DOCUMENTATION.md and to https://github.com/sapogov1978/aelev/blob/main/docs/encyclopedia/deep-provider.md. Retain this repository's normative and operational documentation with every release. Use the documentation from the exact release commit; AELEV's encyclopedia pins source snapshots that may predate this checkout and is neither a substitute for local release documentation nor a build/runtime input.

Read `README.md`, `SPEC.md`, `USER_MANUAL.md`, the accepted ADRs, `release.json`,
the opaque contract and `provider.lock.json` before editing. This repository owns
the Deep Screening inference implementation, prompt, OpenAI credential and
image healthcheck. It never owns the Deep Screening queue, storage, policy,
site collection, operator controls, UI or Kafka contracts.

Use `apply_patch` for manual edits, update `CHANGELOG.md`, preserve the opaque
owner/task contract and never commit secrets or runtime data. Build does not
start containers or call OpenAI. Release only immutable digest-pinned images
with SBOM, provenance and signature.
