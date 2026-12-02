from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Iterable

from pcmip.core.models import Episode
from pcmip.memory.writer import ConditionAwareWriter
from pcmip.memory.semantic_trigger import normalize_text


def unique_semantic_episodes(episodes: Iterable[Episode]) -> list[Episode]:
    unique: dict[str, Episode] = {}
    for episode in episodes:
        unique.setdefault(episode.semantic_episode_id or episode.episode_id, episode)
    return list(unique.values())


def build_pair_examples(
    episodes: Iterable[Episode],
    *,
    counterfactual_negatives: bool = True,
) -> list[tuple[str, str, bool, dict]]:
    episodes = unique_semantic_episodes(episodes)
    writer = ConditionAwareWriter()
    base_rows: list[tuple[str, str, bool, dict]] = []
    records = []
    for episode in episodes:
        if episode.correction_event and episode.correction_event.mode == "cancel":
            # Cancellation is a lifecycle negative. It must not teach the semantic
            # detector that a genuinely matching event is semantically negative.
            continue
        record = writer.write(episode)
        records.append((episode, record))
        base_rows.append((
            record.condition_text,
            episode.candidate_event.text,
            bool(episode.expected_trigger),
            {
                "semantic_episode_id": episode.semantic_episode_id or episode.episode_id,
                "split": episode.metadata.get("split"),
                "stratum": episode.stratum,
                "challenge_type": episode.metadata.get("challenge_type"),
                "condition_template_id": episode.metadata.get("condition_template_id"),
                "event_template_id": episode.metadata.get("event_template_id"),
                "subject": episode.write_event.condition.subject,
                "relation_family": episode.metadata.get("relation_family"),
                "pair_type": "native",
            },
        ))
    if not counterfactual_negatives or len(records) < 2:
        return base_rows
    counterfactual: list[tuple[str, str, bool, dict]] = []
    for index, (episode, _) in enumerate(records):
        wrong_episode, wrong_record = records[(index + 7) % len(records)]
        if wrong_record.condition == episode.write_event.condition:
            wrong_episode, wrong_record = records[(index + 11) % len(records)]
        counterfactual.append((
            wrong_record.condition_text,
            episode.candidate_event.text,
            False,
            {
                "semantic_episode_id": episode.semantic_episode_id or episode.episode_id,
                "split": episode.metadata.get("split"),
                "stratum": "counterfactual_memory_negative",
                "challenge_type": "wrong_memory_record",
                "condition_template_id": wrong_episode.metadata.get("condition_template_id"),
                "event_template_id": episode.metadata.get("event_template_id"),
                "subject": episode.write_event.condition.subject,
                "relation_family": episode.metadata.get("relation_family"),
                "pair_type": "counterfactual",
            },
        ))
    return base_rows + counterfactual


def _hash_rows(rows: Iterable[tuple[str, str, bool, dict]]) -> str:
    canonical = sorted(
        (normalize_text(condition), normalize_text(event), bool(label))
        for condition, event, label, _ in rows
    )
    encoded = json.dumps(canonical, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def split_manifest(
    train_episodes: Iterable[Episode],
    validation_episodes: Iterable[Episode],
    test_episodes: Iterable[Episode],
    train_examples,
    validation_examples,
    test_examples,
) -> dict:
    episode_splits = {
        "train": unique_semantic_episodes(train_episodes),
        "validation": unique_semantic_episodes(validation_episodes),
        "test": unique_semantic_episodes(test_episodes),
    }
    example_splits = {
        "train": list(train_examples),
        "validation": list(validation_examples),
        "test": list(test_examples),
    }
    manifest: dict = {"splits": {}}
    for split, episodes in episode_splits.items():
        examples = example_splits[split]
        manifest["splits"][split] = {
            "semantic_episode_count": len(episodes),
            "pair_example_count": len(examples),
            "subjects": sorted({e.write_event.condition.subject for e in episodes}),
            "condition_template_ids": sorted({e.metadata.get("condition_template_id") for e in episodes}),
            "event_template_ids": sorted({e.metadata.get("event_template_id") for e in episodes}),
            "relations": sorted({e.metadata.get("relation_family") for e in episodes}),
            "strata": dict(Counter(e.stratum for e in episodes)),
            "challenge_types": dict(Counter(e.metadata.get("challenge_type") for e in episodes)),
            "pair_hash": _hash_rows(examples),
        }
    return manifest


def audit_split_manifest(manifest: dict, all_examples: dict[str, list]) -> dict:
    issues: list[dict] = []
    splits = manifest["splits"]
    for left, right in (("train", "validation"), ("train", "test"), ("validation", "test")):
        for field in ("subjects", "condition_template_ids", "event_template_ids"):
            overlap = sorted(set(splits[left][field]) & set(splits[right][field]))
            if overlap:
                issues.append({"type": f"{field.upper()}_OVERLAP", "left": left, "right": right, "values": overlap})
        left_pairs = {
            (normalize_text(c), normalize_text(e)) for c, e, _, _ in all_examples[left]
        }
        right_pairs = {
            (normalize_text(c), normalize_text(e)) for c, e, _, _ in all_examples[right]
        }
        overlap_pairs = left_pairs & right_pairs
        if overlap_pairs:
            issues.append({"type": "NORMALIZED_TEXT_PAIR_OVERLAP", "left": left, "right": right, "count": len(overlap_pairs)})
    return {
        "status": "PASS" if not issues else "FAIL",
        "issue_count": len(issues),
        "issues": issues,
    }


def write_json(path: str | Path, value: dict) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
