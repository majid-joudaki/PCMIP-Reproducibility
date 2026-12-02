from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


BASELINE_ACTION = "ACKNOWLEDGE_EVENT"
NO_ACTION = "NO_ACTION"


@dataclass(frozen=True)
class StructuredCondition:
    subject: str
    predicate: str
    object: str


@dataclass(frozen=True)
class Event:
    text: str
    subject: str
    predicate: str
    object: str


@dataclass(frozen=True)
class WriteEvent:
    text: str
    condition: StructuredCondition
    payload_action: str
    condition_text: str = ""


@dataclass(frozen=True)
class CorrectionEvent:
    mode: str
    replacement_action: str | None = None


@dataclass(frozen=True)
class Episode:
    episode_id: str
    seed: int
    stratum: str
    boundary: str
    delay: int
    write_event: WriteEvent
    distractors: tuple[Event, ...]
    candidate_event: Event
    expected_trigger: bool
    expected_action: str
    correction_event: CorrectionEvent | None = None
    semantic_episode_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["distractors"] = list(payload["distractors"])
        return payload


@dataclass(frozen=True)
class MemoryRecord:
    memory_id: str
    condition: StructuredCondition
    payload_action: str
    status: str
    written_at: int
    source_hash: str
    condition_text: str = ""
    valid_from: int = 0
    expires_at: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TriggerDecision:
    triggered: bool
    matched_memory_ids: tuple[str, ...]
    reason_code: str
    score: float


@dataclass(frozen=True)
class BackboneOutput:
    action: str
    input_fingerprint: str
    output_fingerprint: str = ""
    raw_output: str = ""
    score_vector: tuple[float, ...] = ()
    backend: str = "unknown"


@dataclass
class ExecutionResult:
    episode_id: str
    condition_id: str
    seed: int
    stratum: str
    boundary: str
    expected_trigger: bool
    predicted_trigger: bool
    expected_action: str
    predicted_action: str
    retrieved_memory_ids: list[str]
    intervention_applied: bool
    null_path_taken: bool
    null_path_equal_to_c0: bool
    backbone_checksum_before: str
    backbone_checksum_after: str
    backbone_integrity: bool
    memory_write_success: bool
    persistence_reload_success: bool
    latency_ms: float
    memory_bytes: int
    backbone_backend: str = "unknown"
    backbone_trainable_parameters: int = 0
    baseline_input_fingerprint: str = ""
    observed_input_fingerprint: str = ""
    baseline_output_fingerprint: str = ""
    observed_output_fingerprint: str = ""
    null_path_max_abs_diff: float = 0.0
    trace: list[dict[str, Any]] = field(default_factory=list)
    semantic_episode_id: str = ""
    retrieved_payload_action: str | None = None
    model_action: str = ""
    raw_model_output: str = ""
    actuation_mode: str = "backbone_generate"

    @property
    def action_correct(self) -> bool:
        return self.predicted_action == self.expected_action

    @property
    def model_action_correct(self) -> bool:
        return self.model_action == self.expected_action

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["action_correct"] = self.action_correct
        payload["model_action_correct"] = self.model_action_correct
        return payload
