"""Exact owner-visible compute contract and provider-owned output validation."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, cast
from urllib.parse import urlsplit

OWNER = "deep-screening"
TASK = "SENSOR_SURFACE"
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
MAX_BODY_BYTES = 1024 * 1024
SEMANTIC_PROFILE = "sensor-surface-evidence-v2"
MAX_FEEDBACK_BYTES = 32 * 1024
MAX_FEEDBACK_EXAMPLES = 4
DECISIONS = frozenset({"SUITABLE", "UNSUITABLE", "REVIEW"})
ROLE_PROOFS = {
    "SENSOR": frozenset({"UPDATE_CONTINUITY"}),
    "ACTOR": frozenset({"AVAILABLE_INTERACTION"}),
    "BOTH": frozenset({"UPDATE_CONTINUITY", "AVAILABLE_INTERACTION"}),
}
SUBJECT_FIELDS = frozenset(
    {
        "policy_ref",
        "publication_id",
        "snapshot_digest",
        "title",
        "description",
        "source_language",
        "positive_terms",
        "negative_terms",
    }
)


class RequestInvalid(ValueError):
    """Opaque request did not match the exact owner contract."""


@dataclass(frozen=True, slots=True)
class InferenceRequest:
    request_id: str
    input: dict[str, Any]


def parse_request(value: object, release_digest: str) -> InferenceRequest:
    if not isinstance(value, dict):
        raise RequestInvalid("DSS_PROVIDER_REQUEST_INVALID")
    payload = cast(dict[str, object], value)
    request_id = payload.get("request_id")
    model_input = payload.get("input")
    if (
        set(payload)
        != {"schema_version", "owner", "task", "request_id", "release_digest", "input"}
        or payload.get("schema_version") != 1
        or payload.get("owner") != OWNER
        or payload.get("task") != TASK
        or payload.get("release_digest") != release_digest
        or not isinstance(request_id, str)
        or not 0 < len(request_id) <= 240
        or not isinstance(model_input, dict)
        or len(json.dumps(model_input, ensure_ascii=False).encode()) > MAX_BODY_BYTES
    ):
        raise RequestInvalid("DSS_PROVIDER_REQUEST_INVALID")
    validated = cast(dict[str, Any], model_input)
    validate_input(validated)
    return InferenceRequest(request_id, validated)


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def _hash(value: object) -> bool:
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def _input_text(value: object, maximum: int) -> bool:
    return _text(value, maximum) and bool(cast(str, value).strip())


def validate_input(model_input: dict[str, Any]) -> None:
    """Validate the opted-in semantic payload without fetching or interpreting it."""
    if (
        model_input.get("semantic_profile") != SEMANTIC_PROFILE
        or len(json.dumps(model_input, ensure_ascii=False).encode()) > MAX_BODY_BYTES
        or not _url(model_input.get("target_url"))
    ):
        raise RequestInvalid("DSS_PROVIDER_SEMANTIC_INPUT_INVALID")
    raw_snapshot = model_input.get("subject_snapshot")
    if not isinstance(raw_snapshot, dict):
        raise RequestInvalid("DSS_PROVIDER_SUBJECT_SNAPSHOT_INVALID")
    snapshot = cast(dict[str, Any], raw_snapshot)
    if frozenset(snapshot) != SUBJECT_FIELDS:
        raise RequestInvalid("DSS_PROVIDER_SUBJECT_SNAPSHOT_INVALID")
    if (
        not _hash(snapshot["policy_ref"])
        or not _input_text(snapshot["publication_id"], 240)
        or not _input_text(snapshot["title"], 300)
        or not _input_text(snapshot["description"], 4000)
        or not _input_text(snapshot["source_language"], 35)
        or re.fullmatch(
            r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", snapshot["source_language"]
        )
        is None
        or not _hash(snapshot["snapshot_digest"])
    ):
        raise RequestInvalid("DSS_PROVIDER_SUBJECT_SNAPSHOT_INVALID")
    positive = snapshot["positive_terms"]
    negative = snapshot["negative_terms"]
    for raw_terms, minimum in ((positive, 1), (negative, 0)):
        if not isinstance(raw_terms, list):
            raise RequestInvalid("DSS_PROVIDER_SUBJECT_SNAPSHOT_INVALID")
        terms = cast(list[object], raw_terms)
        if (
            not minimum <= len(terms) <= 499
            or any(not _input_text(term, 12000) for term in terms)
            or len(set(cast(list[str], terms))) != len(terms)
        ):
            raise RequestInvalid("DSS_PROVIDER_SUBJECT_SNAPSHOT_INVALID")
    if set(positive) & set(negative):
        raise RequestInvalid("DSS_PROVIDER_SUBJECT_SNAPSHOT_INVALID")
    bound = {key: value for key, value in snapshot.items() if key != "snapshot_digest"}
    if (
        "sha256:" + hashlib.sha256(_canonical(bound)).hexdigest()
        != snapshot["snapshot_digest"]
    ):
        raise RequestInvalid("DSS_PROVIDER_SUBJECT_SNAPSHOT_DIGEST_MISMATCH")
    observed = model_input.get("observed_at")
    if (
        not isinstance(observed, str)
        or re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})",
            observed,
        )
        is None
    ):
        raise RequestInvalid("DSS_PROVIDER_OBSERVATION_TIME_INVALID")
    try:
        instant = datetime.fromisoformat(observed.replace("Z", "+00:00"))
    except ValueError:
        raise RequestInvalid("DSS_PROVIDER_OBSERVATION_TIME_INVALID") from None
    if instant.tzinfo is None or instant > datetime.now(UTC):
        raise RequestInvalid("DSS_PROVIDER_OBSERVATION_TIME_INVALID")
    raw_documents = model_input.get("documents")
    if not isinstance(raw_documents, list):
        raise RequestInvalid("DSS_PROVIDER_DOCUMENTS_INVALID")
    documents = cast(list[object], raw_documents)
    if len(documents) > 8:
        raise RequestInvalid("DSS_PROVIDER_DOCUMENTS_INVALID")
    for raw_document in documents:
        if not isinstance(raw_document, dict):
            raise RequestInvalid("DSS_PROVIDER_DOCUMENT_INVALID")
        document = cast(dict[str, object], raw_document)
        if not _url(document.get("url")) or not _hash(document.get("content_digest")):
            raise RequestInvalid("DSS_PROVIDER_DOCUMENT_INVALID")
    if "quality_feedback" in model_input:
        _feedback(model_input["quality_feedback"], snapshot["policy_ref"])


def _feedback(value: object, policy_ref: str) -> None:
    if not isinstance(value, dict):
        raise RequestInvalid("DSS_PROVIDER_QUALITY_FEEDBACK_INVALID")
    feedback = cast(dict[str, object], value)
    if (
        set(feedback) != {"schema_version", "policy_ref", "examples"}
        or type(feedback.get("schema_version")) is not int
        or feedback.get("schema_version") != 1
        or feedback.get("policy_ref") != policy_ref
        or len(_canonical(feedback)) > MAX_FEEDBACK_BYTES
    ):
        raise RequestInvalid("DSS_PROVIDER_QUALITY_FEEDBACK_INVALID")
    raw_examples = feedback["examples"]
    if not isinstance(raw_examples, list):
        raise RequestInvalid("DSS_PROVIDER_QUALITY_FEEDBACK_INVALID")
    examples = cast(list[object], raw_examples)
    if len(examples) > MAX_FEEDBACK_EXAMPLES:
        raise RequestInvalid("DSS_PROVIDER_QUALITY_FEEDBACK_INVALID")
    seen: set[str] = set()
    for raw_example in examples:
        if not isinstance(raw_example, dict):
            raise RequestInvalid("DSS_PROVIDER_QUALITY_FEEDBACK_INVALID")
        example = cast(dict[str, object], raw_example)
        if (
            set(example) != {"case_id", "input", "correct_labels", "reason"}
            or not _input_text(example.get("case_id"), 160)
            or example["case_id"] in seen
            or not _input_text(example.get("reason"), 2000)
        ):
            raise RequestInvalid("DSS_PROVIDER_QUALITY_FEEDBACK_INVALID")
        seen.add(cast(str, example["case_id"]))
        raw_material = example["input"]
        raw_labels = example["correct_labels"]
        if not isinstance(raw_material, dict) or not isinstance(raw_labels, list):
            raise RequestInvalid("DSS_PROVIDER_QUALITY_FEEDBACK_INVALID")
        material = cast(dict[str, object], raw_material)
        labels = cast(list[object], raw_labels)
        if (
            set(material) != {"url", "material_digest", "excerpt"}
            or not _url(material.get("url"))
            or not _hash(material.get("material_digest"))
            or not _input_text(material.get("excerpt"), 8000)
            or not 1 <= len(labels) <= 3
            or any(
                not isinstance(label, str) or label not in DECISIONS for label in labels
            )
            or len(set(cast(list[str], labels))) != len(labels)
        ):
            raise RequestInvalid("DSS_PROVIDER_QUALITY_FEEDBACK_INVALID")


def validate_output(
    value: object, model_input: dict[str, Any] | None = None
) -> dict[str, object]:
    """Keep explicit legacy reads; new inference binds v2 proofs to current material."""
    current_documents: set[tuple[str, str]] | None = None
    if model_input is not None:
        validate_input(model_input)
        current_documents = {
            (document["url"], document["content_digest"])
            for document in model_input["documents"]
        }
    if not isinstance(value, dict):
        raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
    output = cast(dict[str, object], value)
    decision = output.get("decision")
    raw_candidates = output.get("candidates")
    candidates = (
        cast(list[object], raw_candidates) if isinstance(raw_candidates, list) else None
    )
    unknown_scope = output.get("unknown_scope")
    if (
        set(output) != {"decision", "candidates", "unknown_scope"}
        or not isinstance(decision, str)
        or decision not in DECISIONS
        or candidates is None
        or len(candidates) > 128
        or not _text(unknown_scope, 1400 if current_documents is not None else 2000)
        or (decision == "SUITABLE") != bool(candidates)
    ):
        raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
    seen: set[str] = set()
    for raw_candidate in candidates:
        if not isinstance(raw_candidate, dict):
            raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
        candidate = cast(dict[str, object], raw_candidate)
        raw_points = candidate.get("access_points")
        points = (
            cast(list[object], raw_points) if isinstance(raw_points, list) else None
        )
        if (
            set(candidate) != {"seed_url", "description", "access_points"}
            or not _url(candidate.get("seed_url"))
            or not _text(candidate.get("description"), 160)
            or points is None
            or not points
            or len(points) > 128
        ):
            raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
        if current_documents is not None and candidate["seed_url"] not in {
            url for url, _digest in current_documents
        }:
            raise RuntimeError("PROVIDER_RUNTIME_EVIDENCE_INVALID")
        for raw_point in points:
            if not isinstance(raw_point, dict):
                raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
            point = cast(dict[str, object], raw_point)
            url = point.get("url")
            evidence_digest = point.get("evidence_digest")
            if (
                set(point)
                != (
                    {"url", "description", "evidence_url", "evidence_digest"}
                    | ({"role", "proofs"} if current_documents is not None else set())
                )
                or not _url(url)
                or not _text(point.get("description"), 160)
                or not _url(point.get("evidence_url"))
                or not isinstance(evidence_digest, str)
                or DIGEST.fullmatch(evidence_digest) is None
                or url in seen
            ):
                raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
            if current_documents is not None:
                _proofs(point, current_documents)
            seen.add(cast(str, url))
    return output


def _proofs(point: dict[str, object], documents: set[tuple[str, str]]) -> None:
    role = point.get("role")
    raw_proofs = point.get("proofs")
    if (
        not isinstance(role, str)
        or role not in ROLE_PROOFS
        or not isinstance(raw_proofs, list)
        or point["url"] not in {url for url, _digest in documents}
        or (point["evidence_url"], point["evidence_digest"]) not in documents
    ):
        raise RuntimeError("PROVIDER_RUNTIME_EVIDENCE_INVALID")
    proofs = cast(list[object], raw_proofs)
    if not 1 <= len(proofs) <= 8:
        raise RuntimeError("PROVIDER_RUNTIME_EVIDENCE_INVALID")
    kinds: set[str] = set()
    for raw_proof in proofs:
        if not isinstance(raw_proof, dict):
            raise RuntimeError("PROVIDER_RUNTIME_EVIDENCE_INVALID")
        proof = cast(dict[str, object], raw_proof)
        if (
            set(proof) != {"kind", "evidence_url", "evidence_digest", "explanation"}
            or not isinstance(proof.get("kind"), str)
            or proof["kind"] not in ROLE_PROOFS[role]
            or not _input_text(proof.get("explanation"), 1000)
            or not _url(proof.get("evidence_url"))
            or not _hash(proof.get("evidence_digest"))
            or (proof["evidence_url"], proof["evidence_digest"]) not in documents
        ):
            raise RuntimeError("PROVIDER_RUNTIME_EVIDENCE_INVALID")
        kinds.add(cast(str, proof["kind"]))
    if frozenset(kinds) != ROLE_PROOFS[role]:
        raise RuntimeError("PROVIDER_RUNTIME_EVIDENCE_INVALID")


def _text(value: object, maximum: int) -> bool:
    return isinstance(value, str) and 0 < len(value) <= maximum


def _url(value: object) -> bool:
    if not isinstance(value, str) or len(value) > 4096:
        return False
    try:
        parsed = urlsplit(value)
    except ValueError:
        return False
    return (
        parsed.scheme in {"http", "https"}
        and bool(parsed.hostname)
        and not parsed.username
        and not parsed.password
        and not parsed.fragment
    )


def response(
    request: InferenceRequest, release_digest: str, output: dict[str, object]
) -> dict[str, object]:
    return {
        "schema_version": 1,
        "owner": OWNER,
        "task": TASK,
        "request_id": request.request_id,
        "release_digest": release_digest,
        "output": output,
    }
