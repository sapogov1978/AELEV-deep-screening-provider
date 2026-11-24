# Owner-PKI receiver: source review, 2026-11-24

This is source-current evidence, not a signed image or production admission.
The historical 2026-11-13 native scans, TLS advisory review, signatures and live
quality reports keep their original exact-image scope. No new Docker/runtime,
issuer, provider account or billable inference was inspected by the source author.

The reviewed change replaces agent delivery with existing pem-files-v1 and
ADR-0166's explicit owner lifecycle settings/report. The immutable identity
policy still has five fields. AELEV_PROVIDER_CERTIFICATE_LIFECYCLE_CONFIG
names a trusted read-only settings file; Translation's normal network entrypoint
uses transport.json.certificate_lifecycle_config instead of an env override.
There is no default report filename, certificate ID, new issuer or global catalog.

The report reader binds exact consumer_owner, complete unique declared ID set,
actual public leaf SHA/expiry, ready/renewal_healthy, <=180s checked_at, finite
nonfuture last_success_at and >30d ordinary leaf/CA runway. It reuses the existing
pinned CPython public-certificate decoder without a subprocess or new dependency.
Own key/CA/EKU validation still uses the existing bounded MemoryBIO handshake.
Missing, foreign, unhealthy, malformed, stale or changed configuration blocks use.
Per-dispatch exact peer URI and handshake-context checks remain, as do session
rejection on replacement trust and reload without listener restart. A report-only
timestamp refresh does not unnecessarily replace the same TLS context.

An independent source read of the shared receiver and Translation config carrier
found no blocking conflict with the common owner-PKI contract. The current
security profile updates only source hashes and review scope; it does not relabel
historical image evidence. Application process-execution surfaces, dependency/model/
prompt locks, OS/base image and opaque inference contracts are unchanged.

Validation in the existing Python3.13 environment:

- ruff format --check . and ruff check .: passed.
- strict pyright: zero errors and warnings.
- pytest -q: 97 passed, 2 skipped.
- Skipped checks, when present, require an explicitly built runtime image; they
  were not silently counted as successful image validation.
- TLS fixtures create only ephemeral test certificates and a counting/stub app;
  they perform no model call and do not approve a production local CA.

Current application source hashes:

- `src/aelev_deep_screening_provider/__init__.py`: `aecc1815495051fb9cd640d10ec35182ac802034b91e9c05731039b9b0b048c7`
- `src/aelev_deep_screening_provider/__main__.py`: `17ab63547deb02d974187f69cffb7253264de815ac511f16b34b8cdb91d7d21a`
- `src/aelev_deep_screening_provider/app.py`: `a2e43473de63bee71081a6f97e4fcb7e4f0c9f66dbc2b02dddeafa42bc65c25a`
- `src/aelev_deep_screening_provider/contract.py`: `dafceb2623b487c0a526fdd1e42d26557e5c41810ca33cffc6c3ec3a20a00b2a`
- `src/aelev_deep_screening_provider/engine.py`: `d66a859964bfc8ebe71d3e99768acf3c33fc5faa1a0d7e40950e608a83a50e75`
- `src/aelev_deep_screening_provider/health.py`: `98d1b26f17c0d9fe66007850cae08e922b7f7151e440f434172902a3f8a53f90`
- `src/aelev_deep_screening_provider/media.py`: `3e8ebb9ed73a3a9974a7a40f8e4339ba79e1d3c3e765e84f32628378d2ac71fa`
- `src/aelev_deep_screening_provider/tls_identity.py`: `d4e1e3b4c3747c3597d958fa9d6907b8066a3dd0e97bae52530ef8447e4a0b97`
- `src/aelev_deep_screening_provider/tls_server.py`: `5365715854cd85fc0ff4d29813193197fd83b11ec31b1847a7cad53d66b272e4`

Before release, run the normal current-image scan/probe/signature/admission gates
against the actual new immutable native image. New findings fail closed under
the existing gate. Production still requires approved external PKI and current
owner full-set lifecycle evidence. Model quota and semantic quality are separate.
