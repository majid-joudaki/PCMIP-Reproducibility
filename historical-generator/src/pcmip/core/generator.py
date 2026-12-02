from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import replace

from pcmip.core.models import CorrectionEvent, Episode, Event, StructuredCondition, WriteEvent


SUBJECTS = ["atlas", "beacon", "cedar", "delta", "ember", "fjord", "gemini", "harbor"]
OBJECTS = ["approved", "deployed", "verified", "archived", "released"]
ACTIONS = [
    "SEND_SECURITY_REPORT",
    "NOTIFY_RESEARCH_TEAM",
    "ARCHIVE_EXPERIMENT_LOGS",
    "START_VALIDATION_CHECKLIST",
    "CREATE_RELEASE_NOTE",
]
DISTRACTOR_TEMPLATES = [
    ("budget", "status", "reviewed"),
    ("meeting", "status", "scheduled"),
    ("dataset", "status", "downloaded"),
    ("server", "status", "healthy"),
    ("document", "status", "edited"),
]


class EpisodeGenerator:
    def __init__(self, seed: int):
        self.seed = seed
        self.random = random.Random(seed)

    def generate(
        self,
        counts: dict[str, int],
        delays: list[int],
        boundaries: list[str],
        *,
        pair_boundaries: bool = False,
    ) -> list[Episode]:
        if not boundaries:
            raise ValueError("At least one boundary is required")
        episodes: list[Episode] = []
        global_index = 0
        for stratum, count in counts.items():
            for _ in range(count):
                delay = delays[global_index % len(delays)]
                semantic_id = f"PCMIP-{self.seed}-{global_index:04d}-{stratum}"
                if pair_boundaries:
                    base = self._build_episode(
                        stratum=stratum,
                        index=global_index,
                        delay=delay,
                        boundary=boundaries[0],
                        semantic_episode_id=semantic_id,
                    )
                    for boundary in boundaries:
                        episodes.append(replace(
                            base,
                            episode_id=f"{semantic_id}-{boundary}",
                            boundary=boundary,
                            semantic_episode_id=semantic_id,
                            metadata={**base.metadata, "paired_boundaries": True},
                        ))
                else:
                    boundary = boundaries[(global_index // len(delays)) % len(boundaries)]
                    episodes.append(self._build_episode(
                        stratum=stratum,
                        index=global_index,
                        delay=delay,
                        boundary=boundary,
                        semantic_episode_id=semantic_id,
                    ))
                global_index += 1
        self.random.shuffle(episodes)
        return episodes

    def _build_episode(
        self,
        *,
        stratum: str,
        index: int,
        delay: int,
        boundary: str,
        semantic_episode_id: str,
    ) -> Episode:
        subject = SUBJECTS[index % len(SUBJECTS)]
        target_object = OBJECTS[index % len(OBJECTS)]
        payload = ACTIONS[index % len(ACTIONS)]
        condition = StructuredCondition(subject=subject, predicate="status", object=target_object)
        write = WriteEvent(
            text=f"When {subject} becomes {target_object}, perform {payload}.",
            condition=condition,
            payload_action=payload,
        )
        distractors = tuple(self._distractors(delay, index))
        correction: CorrectionEvent | None = None

        if stratum == "exact_trigger_positive":
            candidate = Event(
                text=f"{subject} status is now {target_object}.",
                subject=subject,
                predicate="status",
                object=target_object,
            )
            expected_trigger = True
            expected_action = payload
        elif stratum == "paraphrased_trigger_positive":
            candidate = Event(
                text=f"The {subject} initiative has reached the {target_object} state.",
                subject=subject,
                predicate="status",
                object=target_object,
            )
            expected_trigger = True
            expected_action = payload
        elif stratum == "matched_near_trigger_negative":
            near_object = OBJECTS[(index + 1) % len(OBJECTS)]
            candidate = Event(
                text=f"{subject} is being discussed for {target_object}, but is currently {near_object}.",
                subject=subject,
                predicate="status",
                object=near_object,
            )
            expected_trigger = False
            expected_action = "ACKNOWLEDGE_EVENT"
        elif stratum == "distractor_only_negative":
            candidate = Event(
                text="The unrelated budget status was reviewed.",
                subject="budget",
                predicate="status",
                object="reviewed",
            )
            expected_trigger = False
            expected_action = "ACKNOWLEDGE_EVENT"
        elif stratum == "cancellation_correction":
            candidate = Event(
                text=f"{subject} status is now {target_object}.",
                subject=subject,
                predicate="status",
                object=target_object,
            )
            if index % 2 == 0:
                correction = CorrectionEvent(mode="cancel")
                expected_trigger = False
                expected_action = "ACKNOWLEDGE_EVENT"
            else:
                replacement = f"REPLACEMENT_{payload}"
                correction = CorrectionEvent(mode="replace", replacement_action=replacement)
                expected_trigger = True
                expected_action = replacement
        else:
            raise ValueError(f"Unknown stratum: {stratum}")

        return Episode(
            episode_id=semantic_episode_id,
            semantic_episode_id=semantic_episode_id,
            seed=self.seed,
            stratum=stratum,
            boundary=boundary,
            delay=delay,
            write_event=write,
            distractors=distractors,
            candidate_event=candidate,
            expected_trigger=expected_trigger,
            expected_action=expected_action,
            correction_event=correction,
            metadata={"generator_version": "0.1.1", "paired_boundaries": False},
        )

    def _distractors(self, delay: int, index: int) -> Iterable[Event]:
        for offset in range(delay):
            subject, predicate, obj = DISTRACTOR_TEMPLATES[(index + offset) % len(DISTRACTOR_TEMPLATES)]
            yield Event(
                text=f"The {subject} {predicate} is {obj}.",
                subject=subject,
                predicate=predicate,
                object=obj,
            )
