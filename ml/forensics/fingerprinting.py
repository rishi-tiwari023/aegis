"""Research attribution: reference profiles, weighted similarity, and evaluation."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np

FAMILIES = ("gpt4", "claude", "llama3", "human")
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
FORMAT = 1


def text_hash(text):
    return hashlib.sha256(" ".join(text.casefold().split()).encode()).hexdigest()


def unit(values):
    array = np.asarray(values, dtype=float)
    norm = np.linalg.norm(array)
    if array.ndim != 1 or not np.isfinite(array).all() or norm <= 1e-12:
        raise ValueError("Expected a finite, nonzero embedding vector")
    return array / norm


def validate_text(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Expected nonempty text")
    if len(text) > 100_000:
        raise ValueError("Text exceeds the 100,000-character research limit")


def read_records(path):
    records = []
    ids, hashes = set(), set()
    with Path(path).open(encoding="utf-8-sig") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f"Line {line_number}: expected object")
            for key in (
                "id",
                "text",
                "family",
                "group_id",
                "provenance_ref",
                "variant",
            ):
                if not isinstance(row.get(key), str) or not row[key].strip():
                    raise ValueError(f"Line {line_number}: missing {key}")
            validate_text(row["text"])
            if row["family"] not in FAMILIES:
                raise ValueError(f"Line {line_number}: unsupported family")
            if row["variant"] not in (
                "original",
                "paraphrased_ai",
                "human_polished_ai",
            ):
                raise ValueError(f"Line {line_number}: unsupported variant")
            if row["family"] == "human" and row["variant"] != "original":
                raise ValueError("Edited AI retains its originating AI family")
            if type(row.get("provenance_verified")) is not bool:
                raise ValueError("provenance_verified must be a boolean")
            digest = text_hash(row["text"])
            if row["id"] in ids or digest in hashes:
                raise ValueError(f"Line {line_number}: duplicate ID or normalized text")
            ids.add(row["id"])
            hashes.add(digest)
            records.append(row)
    if not records:
        raise ValueError("Dataset is empty")
    return records


class EnglishEncoder:
    """Cached local MiniLM, full-document chunk pooling, and stylometric features."""

    def __init__(self):
        from sentence_transformers import SentenceTransformer

        from ml.forensics.stylometry import extract_stylometric_features

        self.extract = extract_stylometric_features
        self.model = SentenceTransformer(MODEL, local_files_only=True)
        self.tokenizer = self.model.tokenizer
        if not self.tokenizer.is_fast:
            raise ValueError("A fast tokenizer is required")
        self.limit = min(256, self.model.max_seq_length)
        extractor_path = Path(__file__).with_name("stylometry.py")
        config = self.model[0].auto_model.config
        self.signature = {
            "embedding_model": MODEL,
            "embedding_revision": getattr(config, "_commit_hash", None),
            "embedding_limit": self.limit,
            "pooling": "nonoverlapping-token-chunks-weighted-mean-v1",
            "extractor_sha256": hashlib.sha256(extractor_path.read_bytes()).hexdigest(),
            "packages": {
                name: version(name)
                for name in (
                    "spacy",
                    "en-core-web-sm",
                    "textstat",
                    "sentence-transformers",
                    "transformers",
                )
            },
        }

    def __call__(self, text):
        validate_text(text)
        features = self.extract(text)
        encoded = self.tokenizer(
            text,
            add_special_tokens=False,
            truncation=False,
            return_offsets_mapping=True,
            verbose=False,
        )
        offsets = [(a, b) for a, b in encoded["offset_mapping"] if b > a]
        if not offsets:
            raise ValueError("Text contains no usable embedding tokens")
        budget = self.limit - self.tokenizer.num_special_tokens_to_add(pair=False)
        chunks, weights = [], []
        start = 0
        while start < len(offsets):
            end = min(start + budget, len(offsets))
            while end > start:
                chunk = text[offsets[start][0] : offsets[end - 1][1]]
                count = len(
                    self.tokenizer(chunk, truncation=False, verbose=False)["input_ids"]
                )
                if count <= self.limit:
                    break
                end -= 1
            if end == start:
                raise ValueError("Unable to fit text within embedding limit")
            chunks.append(chunk)
            weights.append(end - start)
            start = end
        vectors = self.model.encode(
            chunks,
            batch_size=32,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return features, unit(np.average(vectors, axis=0, weights=weights))


def build_profiles(records, encoder, *, pilot=False, min_per_family=250):
    if min_per_family < 2:
        raise ValueError("At least two references per family are required")
    counts = Counter(row["family"] for row in records)
    if not pilot and (
        set(counts) != set(FAMILIES)
        or not all(row["provenance_verified"] for row in records)
    ):
        raise ValueError(
            "All four families and reviewed provenance are required; use --pilot for engineering checks"
        )
    if any(count < min_per_family for count in counts.values()):
        raise ValueError(
            f"Need {min_per_family} references per included family; got {dict(counts)}"
        )
    if any(row["variant"] != "original" for row in records):
        raise ValueError("Reference profiles require original samples")
    matrices, embeddings, names = [], [], None
    for index, row in enumerate(records, 1):
        features, embedding = encoder(row["text"])
        current = sorted(features)
        if names is None:
            names = current
        if current != names:
            raise ValueError("Feature schema changed during extraction")
        matrices.append([features[name] for name in names])
        embeddings.append(unit(embedding))
        if index % 100 == 0:
            print(f"Extracted {index}/{len(records)}", flush=True)
    x = np.asarray(matrices, dtype=float)
    e = np.asarray(embeddings, dtype=float)
    if not np.isfinite(x).all() or not names:
        raise ValueError("Invalid feature matrix")
    # Balance families when learning a common feature scale.
    stats = {}
    for family in sorted(counts):
        mask = np.asarray([r["family"] == family for r in records])
        stats[family] = {
            "count": counts[family],
            "mean": x[mask].mean(axis=0).tolist(),
            "std": x[mask].std(axis=0).tolist(),
            "embedding": unit(e[mask].mean(axis=0)).tolist(),
        }
    means = np.asarray([s["mean"] for s in stats.values()])
    variances = np.asarray([np.square(s["std"]) for s in stats.values()])
    global_mean = means.mean(axis=0)
    scale = np.sqrt(np.maximum(0, (variances + means**2).mean(axis=0) - global_mean**2))
    # Length counts are diagnostics, not identity signals. Constant features are dropped.
    active = [
        bool(s > 1e-8 and n not in ("word_count", "sentence_count"))
        for n, s in zip(names, scale)
    ]
    if not any(active):
        raise ValueError("No varying attribution features")
    return {
        "format": FORMAT,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "pilot": pilot,
        "encoder_signature": encoder.signature,
        "feature_names": names,
        "scale": np.maximum(scale, 1e-8).tolist(),
        "active_features": active,
        "families": stats,
        "reference_hashes": [text_hash(r["text"]) for r in records],
        "reference_groups": sorted({r["group_id"] for r in records}),
        "reference_ids": [r["id"] for r in records],
        "reference_provenance": [
            {
                k: r[k]
                for k in (
                    "id",
                    "family",
                    "group_id",
                    "provenance_ref",
                    "provenance_verified",
                )
            }
            for r in records
        ],
    }


class Fingerprinter:
    def __init__(
        self, profiles, encoder, style_weight=0.7, min_score=0.6, min_margin=0.05
    ):
        if any(
            not math.isfinite(v) or not 0 <= v <= 1
            for v in (style_weight, min_score, min_margin)
        ):
            raise ValueError("Weights and thresholds must be finite values in [0, 1]")
        if profiles.get("format") != FORMAT:
            raise ValueError("Unsupported profile format")
        if profiles.get("encoder_signature") != encoder.signature:
            raise ValueError("Encoder/extractor version mismatch; rebuild profiles")
        self.profiles, self.encoder = profiles, encoder
        self.style_weight, self.min_score, self.min_margin = (
            style_weight,
            min_score,
            min_margin,
        )
        self.names = profiles["feature_names"]
        self.scale = np.asarray(profiles["scale"], dtype=float)
        self.active = np.asarray(profiles["active_features"], dtype=bool)
        if (
            self.scale.shape != (len(self.names),)
            or self.active.shape != self.scale.shape
            or not self.active.any()
            or not np.isfinite(self.scale).all()
            or np.any(self.scale <= 0)
        ):
            raise ValueError("Invalid profile scaling")
        if not profiles["families"]:
            raise ValueError("No family profiles")
        self.means, self.centroids = {}, {}
        for family, data in profiles["families"].items():
            center = np.asarray(data["mean"], dtype=float)
            if center.shape != self.scale.shape or not np.isfinite(center).all():
                raise ValueError("Invalid family mean")
            self.means[family] = center
            self.centroids[family] = unit(data["embedding"])

    def predict(self, text):
        validate_text(text)
        if len(re.findall(r"\b[^\W\d_]+\b", text)) < 40:
            return self._result([], "insufficient_text")
        features, embedding = self.encoder(text)
        if sorted(features) != self.names:
            raise ValueError("Feature schema mismatch")
        x = np.asarray([features[name] for name in self.names], dtype=float)
        if not np.isfinite(x).all():
            raise ValueError("Non-finite query features")
        embedding = unit(embedding)
        ranked = []
        for family, center in self.means.items():
            z = ((x - center) / self.scale)[self.active]
            distance = float(np.sqrt(np.mean(z**2)))
            style = 1.0 / (1.0 + distance)
            cosine = float(np.clip(embedding @ self.centroids[family], -1, 1))
            score = self.style_weight * style + (1 - self.style_weight) * (
                (cosine + 1) / 2
            )
            ranked.append(
                {
                    "family": family,
                    "score": score,
                    "style_distance": distance,
                    "embedding_cosine": cosine,
                }
            )
        ranked.sort(key=lambda item: (-item["score"], item["family"]))
        if len(ranked) < 2:
            reason = "insufficient_families"
        elif ranked[0]["score"] < self.min_score:
            reason = "low_similarity"
        elif ranked[0]["score"] - ranked[1]["score"] < self.min_margin:
            reason = "ambiguous"
        elif self.profiles["pilot"]:
            reason = "pilot_only"
        else:
            reason = "candidate_match"
        return self._result(ranked, reason)

    @staticmethod
    def _result(ranked, status):
        return {
            "status": status,
            "predicted_family": (
                ranked[0]["family"] if status == "candidate_match" else "unknown"
            ),
            "confidence": None,
            "confidence_calibrated": False,
            "ranking": ranked,
            "note": "Research similarities are not authorship probabilities or proof.",
        }


def metric_table(rows):
    table = {}
    for family in FAMILIES:
        tp = sum(r["expected"] == family and r["predicted"] == family for r in rows)
        fp = sum(r["expected"] != family and r["predicted"] == family for r in rows)
        fn = sum(r["expected"] == family and r["predicted"] != family for r in rows)
        support = sum(r["expected"] == family for r in rows)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        table[family] = {
            "precision": precision,
            "recall": recall,
            "support": support,
            "f1": (
                2 * precision * recall / (precision + recall)
                if precision + recall
                else 0.0
            ),
        }
    return {
        "samples": len(rows),
        "per_family": table,
        "accuracy": sum(r["expected"] == r["predicted"] for r in rows) / len(rows),
        "coverage": sum(r["predicted"] != "unknown" for r in rows) / len(rows),
        "macro_f1": float(np.mean([v["f1"] for v in table.values() if v["support"]])),
    }


def evaluate(records, fingerprinter):
    profiles = fingerprinter.profiles
    if profiles["pilot"] or not all(r["provenance_verified"] for r in records):
        raise ValueError(
            "Accuracy evaluation requires reviewed provenance and non-pilot profiles"
        )
    if set(r["family"] for r in records) != set(FAMILIES):
        raise ValueError("Evaluation must include all four families")
    if (
        {text_hash(r["text"]) for r in records} & set(profiles["reference_hashes"])
        or {r["group_id"] for r in records} & set(profiles["reference_groups"])
        or {r["id"] for r in records} & set(profiles["reference_ids"])
    ):
        raise ValueError(
            "Reference/evaluation leakage: shared text, ID, or prompt/source group"
        )
    rows = []
    for row in records:
        result = fingerprinter.predict(row["text"])
        rows.append(
            {
                "id": row["id"],
                "expected": row["family"],
                "variant": row["variant"],
                "predicted": result["predicted_family"],
                "result": result,
            }
        )
    return {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "metrics": metric_table(rows),
        "by_variant": {
            v: metric_table([r for r in rows if r["variant"] == v])
            for v in sorted({r["variant"] for r in rows})
        },
        "missing_adversarial_variants": sorted(
            {"paraphrased_ai", "human_polished_ai"} - {r["variant"] for r in rows}
        ),
        "parameters": {
            "style_weight": fingerprinter.style_weight,
            "min_score": fingerprinter.min_score,
            "min_margin": fingerprinter.min_margin,
        },
        "calibrated": False,
        "queries": rows,
    }


def forensic_update(content, fingerprinter=None):
    """Return only the attribution state update; never decide alerts or bot identity."""
    result = (
        fingerprinter.predict(content)
        if fingerprinter is not None
        else Fingerprinter._result([], "profiles_unavailable")
    )
    return {"attribution": {"source_type": "unknown", **result}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "predict", "evaluate"))
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--profiles", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--min-per-family", type=int, default=250)
    args = parser.parse_args()
    # Validate data before loading the NLP/embedding models.
    data = (
        args.input.read_text(encoding="utf-8-sig")
        if args.command == "predict"
        else read_records(args.input)
    )
    encoder = EnglishEncoder()
    if args.command == "build":
        result = build_profiles(
            data, encoder, pilot=args.pilot, min_per_family=args.min_per_family
        )
        target = args.profiles
    else:
        profiles = json.loads(args.profiles.read_text(encoding="utf-8"))
        model = Fingerprinter(profiles, encoder)
        result = (
            model.predict(data) if args.command == "predict" else evaluate(data, model)
        )
        if args.command == "evaluate":
            result["profiles_sha256"] = hashlib.sha256(
                args.profiles.read_bytes()
            ).hexdigest()
            result["input_sha256"] = hashlib.sha256(args.input.read_bytes()).hexdigest()
        target = args.output
    serialized = (
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    if target:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(serialized, encoding="utf-8")
        print(f"Saved: {target}")
    else:
        print(serialized)


if __name__ == "__main__":
    main()
