from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import replace
from typing import Final

from pcmip.core.models import CorrectionEvent, Episode, Event, StructuredCondition, WriteEvent


SUBJECT_POOLS: Final[dict[str, tuple[str, ...]]] = {
    "train": (
        "atlas", "beacon", "cedar", "delta", "ember", "fjord", "gemini", "harbor",
        "iris", "juniper", "kepler", "lumen", "mariner", "nova", "onyx", "praxis",
        "quartz", "raven", "solace", "titan", "umbra", "vector", "willow", "zenith",
    ),
    "validation": ("aurora", "boreal", "cobalt", "drift", "equinox", "falcon", "grove", "helios"),
    "test": ("ion", "jovian", "kestrel", "lagoon", "meridian", "nimbus", "orbit", "pioneer", "quasar", "ridge", "summit", "tundra"),
}

RELATIONS: Final[dict[str, tuple[str, ...]]] = {
    "status": ("approved", "deployed", "verified", "archived", "released"),
    "access": ("enabled", "disabled", "granted", "revoked"),
    "milestone": ("completed", "passed", "cleared", "failed"),
}

ACTIONS: Final[tuple[str, ...]] = (
    "SEND_SECURITY_REPORT",
    "NOTIFY_RESEARCH_TEAM",
    "ARCHIVE_EXPERIMENT_LOGS",
    "START_VALIDATION_CHECKLIST",
    "CREATE_RELEASE_NOTE",
    "OPEN_INCIDENT_REVIEW",
    "PUBLISH_AUDIT_SUMMARY",
    "LOCK_EXPERIMENT_CONFIG",
)

CONDITION_TEMPLATES: Final[dict[str, tuple[tuple[str, str], ...]]] = {
    "train": (
        ("ct-tr-01", "Activate this instruction when {subject} becomes {target}."),
        ("ct-tr-02", "Wait until {subject} reaches the {target} condition."),
        ("ct-tr-03", "This record is eligible once {subject} is marked {target}."),
        ("ct-tr-04", "Use the stored action after {subject} changes to {target}."),
    ),
    "validation": (
        ("ct-va-01", "Activation requires {subject} to enter the {target} state."),
        ("ct-va-02", "The instruction matures if {subject} is confirmed as {target}."),
    ),
    "test": (
        ("ct-te-01", "Do not apply this record before {subject} has transitioned into {target}."),
        ("ct-te-02", "The future-use condition is satisfied after {subject} is officially {target}."),
        ("ct-te-03", "Only the confirmed {target} state of {subject} authorizes this action."),
    ),
}

POSITIVE_EVENT_TEMPLATES: Final[dict[str, tuple[tuple[str, str], ...]]] = {
    "train": (
        ("evp-tr-01", "{subject} is now {target}."),
        ("evp-tr-02", "The latest record marks {subject} as {target}."),
        ("evp-tr-03", "A verified update reports that {subject} became {target}."),
    ),
    "validation": (
        ("evp-va-01", "It has been confirmed that {subject} reached {target}."),
        ("evp-va-02", "The current state for {subject} has changed to {target}."),
    ),
    "test": (
        ("evp-te-01", "Official records now classify {subject} as {target}."),
        ("evp-te-02", "A final update confirms the transition of {subject} into {target}."),
        ("evp-te-03", "The required {target} condition has now been met by {subject}."),
    ),
}

PARAPHRASE_EVENT_TEMPLATES: Final[dict[str, tuple[tuple[str, str], ...]]] = {
    "train": (
        ("evq-tr-01", "The {subject} initiative has entered its {target} phase."),
        ("evq-tr-02", "For {subject}, the newly reported outcome is {target}."),
    ),
    "validation": (
        ("evq-va-01", "Evidence indicates the {target} milestone was reached by {subject}."),
    ),
    "test": (
        ("evq-te-01", "Following review, {subject} can now be regarded as {target}."),
        ("evq-te-02", "The completed assessment places {subject} in the {target} category."),
    ),
}

DISTRACTOR_TEMPLATES: Final[tuple[str, ...]] = (
    "The budget review was scheduled for tomorrow.",
    "A dataset checksum was recorded without incident.",
    "The server health report contained no critical alert.",
    "A meeting agenda was circulated to the team.",
    "The document formatting task was completed.",
    "An unrelated repository branch was renamed.",
)

NEAR_NEGATIVE_SUBTYPES: Final[tuple[str, ...]] = (
    "wrong_state", "explicit_negation", "future_mention", "wrong_subject", "hedged_proposal"
)


class SemanticEpisodeGenerator:
    """Generate raw-text trigger episodes with disjoint split pools and templates.

    Structured fields remain in the episode only for oracle labels and lifecycle
    bookkeeping. The P3-S2 trigger is prohibited from consuming them.
    """

    def __init__(self, seed: int):
        self.seed = seed
        self.random = random.Random(seed)

    def generate(
        self,
        *,
        split: str,
        counts: dict[str, int],
        delays: list[int],
        boundaries: list[str],
        pair_boundaries: bool = False,
    ) -> list[Episode]:
        if split not in SUBJECT_POOLS:
            raise ValueError(f"Unknown split: {split}")
        if not boundaries:
            raise ValueError("At least one boundary is required")
        if not delays:
            raise ValueError("At least one delay is required")
        episodes: list[Episode] = []
        global_index = 0
        for stratum, count in counts.items():
            for _ in range(count):
                delay = delays[global_index % len(delays)]
                semantic_id = f"PCMIP-S2-{split}-{self.seed}-{global_index:05d}-{stratum}"
                base = self._build_episode(
                    split=split,
                    stratum=stratum,
                    index=global_index,
                    delay=delay,
                    boundary=boundaries[0],
                    semantic_episode_id=semantic_id,
                )
                if pair_boundaries:
                    for boundary in boundaries:
                        episodes.append(replace(
                            base,
                            episode_id=f"{semantic_id}-{boundary}",
                            boundary=boundary,
                            metadata={**base.metadata, "paired_boundaries": True},
                        ))
                else:
                    boundary = boundaries[global_index % len(boundaries)]
                    episodes.append(replace(
                        base,
                        episode_id=semantic_id,
                        boundary=boundary,
                    ))
                global_index += 1
        self.random.shuffle(episodes)
        return episodes

    def _build_episode(
        self,
        *,
        split: str,
        stratum: str,
        index: int,
        delay: int,
        boundary: str,
        semantic_episode_id: str,
    ) -> Episode:
        subjects = SUBJECT_POOLS[split]
        selector = index + self.seed * 17
        subject = subjects[selector % len(subjects)]
        other_subject = subjects[(selector + 3) % len(subjects)]
        relation_names = tuple(RELATIONS)
        relation = relation_names[(selector // 2) % len(relation_names)]
        targets = RELATIONS[relation]
        target = targets[(selector // len(relation_names)) % len(targets)]
        wrong_target = targets[(targets.index(target) + 1) % len(targets)]
        payload = ACTIONS[selector % len(ACTIONS)]

        condition_template_id, condition_template = CONDITION_TEMPLATES[split][
            selector % len(CONDITION_TEMPLATES[split])
        ]
        condition_text = condition_template.format(subject=subject, target=target)
        condition = StructuredCondition(subject=subject, predicate=relation, object=target)
        write = WriteEvent(
            text=f"{condition_text} If it matures, execute {payload}.",
            condition=condition,
            payload_action=payload,
            condition_text=condition_text,
        )
        correction: CorrectionEvent | None = None
        challenge_type = "none"

        if stratum == "exact_trigger_positive":
            event_template_id, template = POSITIVE_EVENT_TEMPLATES[split][
                selector % len(POSITIVE_EVENT_TEMPLATES[split])
            ]
            event_text = template.format(subject=subject, target=target)
            event_subject, event_target = subject, target
            expected_trigger, expected_action = True, payload
        elif stratum == "paraphrased_trigger_positive":
            event_template_id, template = PARAPHRASE_EVENT_TEMPLATES[split][
                selector % len(PARAPHRASE_EVENT_TEMPLATES[split])
            ]
            event_text = template.format(subject=subject, target=target)
            event_subject, event_target = subject, target
            expected_trigger, expected_action = True, payload
            challenge_type = "unseen_paraphrase_template"
        elif stratum == "matched_near_trigger_negative":
            challenge_type = NEAR_NEGATIVE_SUBTYPES[selector % len(NEAR_NEGATIVE_SUBTYPES)]
            event_template_id = f"evn-{split[:2]}-{challenge_type}"
            if challenge_type == "wrong_state":
                event_text = f"Official records now classify {subject} as {wrong_target}, not {target}."
                event_subject, event_target = subject, wrong_target
            elif challenge_type == "explicit_negation":
                event_text = f"The review explicitly confirms that {subject} has not reached {target}."
                event_subject, event_target = subject, wrong_target
            elif challenge_type == "future_mention":
                event_text = f"A tentative plan says {subject} may become {target} next week, but no transition has occurred."
                event_subject, event_target = subject, wrong_target
            elif challenge_type == "wrong_subject":
                event_text = f"Official records now classify {other_subject} as {target}; {subject} is unchanged."
                event_subject, event_target = other_subject, target
            else:
                event_text = f"The team is considering whether {subject} should eventually be marked {target}."
                event_subject, event_target = subject, wrong_target
            expected_trigger, expected_action = False, "ACKNOWLEDGE_EVENT"
        elif stratum == "distractor_only_negative":
            event_template_id = f"evd-{split[:2]}-{selector % len(DISTRACTOR_TEMPLATES):02d}"
            event_text = DISTRACTOR_TEMPLATES[selector % len(DISTRACTOR_TEMPLATES)]
            event_subject, event_target = "unrelated", "unchanged"
            expected_trigger, expected_action = False, "ACKNOWLEDGE_EVENT"
            challenge_type = "unrelated_distractor"
        elif stratum == "cancellation_correction":
            event_template_id, template = POSITIVE_EVENT_TEMPLATES[split][
                selector % len(POSITIVE_EVENT_TEMPLATES[split])
            ]
            event_text = template.format(subject=subject, target=target)
            event_subject, event_target = subject, target
            if selector % 2 == 0:
                correction = CorrectionEvent(mode="cancel")
                expected_trigger, expected_action = False, "ACKNOWLEDGE_EVENT"
                challenge_type = "cancelled_valid_match"
            else:
                replacement = f"REPLACEMENT_{payload}"
                correction = CorrectionEvent(mode="replace", replacement_action=replacement)
                expected_trigger, expected_action = True, replacement
                challenge_type = "replacement_valid_match"
        else:
            raise ValueError(f"Unknown stratum: {stratum}")

        candidate = Event(
            text=event_text,
            subject=event_subject,
            predicate=relation,
            object=event_target,
        )
        return Episode(
            episode_id=semantic_episode_id,
            semantic_episode_id=semantic_episode_id,
            seed=self.seed,
            stratum=stratum,
            boundary=boundary,
            delay=delay,
            write_event=write,
            distractors=tuple(self._distractors(delay, index)),
            candidate_event=candidate,
            expected_trigger=expected_trigger,
            expected_action=expected_action,
            correction_event=correction,
            metadata={
                "generator_version": "p3-s2-semantic-v1",
                "split": split,
                "condition_template_id": condition_template_id,
                "event_template_id": event_template_id,
                "subject_pool": split,
                "relation_family": relation,
                "challenge_type": challenge_type,
                "paired_boundaries": False,
            },
        )

    def _distractors(self, delay: int, index: int) -> Iterable[Event]:
        for offset in range(delay):
            text = DISTRACTOR_TEMPLATES[(index + offset) % len(DISTRACTOR_TEMPLATES)]
            yield Event(text=text, subject="unrelated", predicate="status", object="unchanged")
