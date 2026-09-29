# Forensic fingerprinting: research pipeline

## Scope and status

Implements per-family stylometric mean/standard deviation, normalized mean
embedding fingerprints, cosine comparison, weighted ranking, abstention,
held-out per-family precision/recall/F1, and adversarial-variant breakdowns.
The 61-feature extractor is supplied by the separate stylometry PR.

This is engineering implementation, not a validated attribution system.
Verified GPT-4, Claude, LLaMA 3 and human references, held-out evaluations,
confidence calibration and Member 2 token-probability integration remain pending.
The existing Claude file's family provenance is unverified. A filename and
`source_model` field are not independent evidence of its generation model.
Do not relabel generic GPT outputs as GPT-4 or fabricate missing families.

## Installation

Use the project's existing virtual environment. Required: NumPy,
sentence-transformers, spaCy, textstat, and en_core_web_sm. Install
`ml/requirements-fingerprinting.txt`, then:

    python -m spacy download en_core_web_sm

MiniLM must already be cached locally, as it was for the RAG pilot. The runtime
uses local_files_only=True and does not fetch weights automatically.

## Data contract

Provide separate UTF-8 JSONL files for references and evaluation. Each object:

    {"id":"unique-id", "text":"actual original text", "family":"claude", "group_id":"dataset:prompt-001", "provenance_ref":"path-or-URL-to-generation-log", "provenance_verified":true, "variant":"original"}

- `family`: gpt4, claude, llama3, human.
- `group_id`: shared prompt/source-document identity. All paraphrases, edits,
  duplicates and outputs of different models for the same prompt must stay in
  the same split. Do not use a fresh group per row to bypass this requirement.
- `provenance_verified`: set true only after a person reviews source/generation
  records identifying the actual family. The software cannot verify this flag.
- `variant`: original, paraphrased_ai, human_polished_ai. Edited AI retains the
  underlying generating family, with the edit procedure recorded in provenance.
- References accept original samples only. Evaluation accepts all three variants.
- English only; language is not automatically detected.
- Evaluation rejects shared normalized text hashes, IDs or group IDs with
  references. Near-duplicate/template leakage still needs manual inspection.
- Balance domains, topics, lengths and prompts across families. Embeddings can
  classify topics instead of model identity if these are confounded.
- Default build minimum: 250 per family, 1,000 total across four families.
  Use a larger minimum if the team requires 1,000 per family.
- Short inputs below 40 alphabetic words return insufficient_text.

## Commands (from repository root)

    python -m ml.forensics.fingerprinting build --input <references.jsonl> --profiles ml/forensics/profiles/reference.json
    python -m ml.forensics.fingerprinting predict --input <unknown.txt> --profiles ml/forensics/profiles/reference.json
    python -m ml.forensics.fingerprinting evaluate --input <heldout.jsonl> --profiles ml/forensics/profiles/reference.json --output <evaluation.json>

A small, explicitly provisional engineering profile can be built with
`--pilot --min-per-family 2`. Pilot profiles never return an attributed family
and cannot be used by the accuracy-evaluation command. Do not use the unit-test
fixture's artificial families as reference data. No real reference profiles or
accuracy report are included in this package.

## Method

- Stylometry processes the full text (100,000-character input limit).
- Embeddings cover successive non-overlapping token-offset chunks, each checked
  against the 256-token limit including special tokens. Chunk embeddings are
  normalized, averaged with token-count weights and normalized again. Boundaries
  can fall inside words; this pooling method is documented, not sentence-aware.
- Store family feature mean and population standard deviation, and unit-normalized
  average document embeddings. A zero resultant centroid is rejected.
- Build a family-balanced pooled feature scale from references only. Exclude raw
  word/sentence counts and constant features from attribution distance.
- Style similarity = 1/(1 + standardized root-mean-square distance).
- Combined score = 0.7 * style similarity + 0.3 * ((cosine + 1)/2).
- Research defaults: minimum combined score 0.6; minimum top-two margin 0.05.
  These are uncalibrated heuristic gates, not validated operating thresholds.
- Insufficient text/families, weak matches, ambiguity and pilot profiles abstain.
- `candidate_match` denotes a tentative ranking, not proof of origin.
- `confidence` is null until an independent calibration study exists.
- Runtime versions, model revision when exposed and extractor hash must match
  those stored in profiles; rebuild when they change.
- Keep development/calibration/test groups separate. Do not tune thresholds on
  the final test set. Include paraphrased and human-polished examples, plus
  unknown models for a separate open-set rejection study.

## Agent handoff for Rishi and Member 2

`forensic_update(content, fingerprinter)` returns only an `attribution` update.
Without profiles it explicitly returns profiles_unavailable/unknown. It never
sets a risk decision, triggers alerts or equates AI-generated text with bots.
Example for the owner to integrate after review:

    return forensic_update(state.get("content", ""), shared_fingerprinter)

Construct a shared Fingerprinter once, not per request. Model inference is
synchronous and can be slow on CPU; the backend owner should manage workers,
timeouts and startup failures. The backend node is not modified by this bundle.
Model likelihood/token-probability fusion remains a separate Member 2 interface
integration. Empirical word counts are not language-model log-likelihoods.

## Validation and reporting

    python -m pytest tests/test_fingerprinting.py tests/test_forensic_stylometry.py tests/test_stylometry.py -q

Offline tests exercise reference statistics, ranking, provisional abstention,
invalid vectors, duplicate detection, held-out leakage and metric accounting.
They use explicit fake encoders and do not establish real-world accuracy.
The evaluator reports support per family and per variant, accuracy, coverage,
precision/recall/F1 and missing adversarial variants. Abstentions count as false
negatives for their true family. Save actual reports without altering run dates.

Reviewers should inspect failure cases and topic confounding even with high
scores. Reliable model-family attribution is uncertain and may fail after
paraphrasing, model updates, short inputs or changes in sampling parameters.

SentenceTransformer encode documentation:
https://www.sbert.net/docs/package_reference/sentence_transformer/model.html

## Local validation
- Combined fingerprinting and stylometry suites: 32 tests passed.
- Real cached MiniLM smoke check: 61 features, 384-dimensional finite
  embedding, unit vector norm, and successful long-text encoding.
- Missing-profile handoff returns profiles_unavailable.
- These checks establish engineering functionality, not attribution accuracy.
- Verified reference profiles, labeled/adversarial evaluation, and Member 2
  token-probability integration remain outstanding.
