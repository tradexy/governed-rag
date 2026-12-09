# governed-rag

Retrieval-augmented generation with the three controls that decide whether a regulated firm can deploy it: **redaction at ingest, entitlements before retrieval, and a provable audit trail.**

![ci](https://github.com/tradexy/governed-rag/actions/workflows/ci.yml/badge.svg)

## The problem

Most RAG examples retrieve first and worry later. That is the wrong order. If a document is ranked before it is authorised, a caller can be shown material they are not cleared for — and nothing in the system can prove what was shown afterwards.

This repo is a small, runnable reference that gets the order right. It is not a framework; it is the envelope you put around retrieval.

## What it does

- **Redacts PII before indexing** — emails, phones, IBANs, NI numbers, postcodes and Luhn-valid card numbers, replaced with stable placeholders. Text that never enters the index cannot leak.
- **Authorises before ranking** — a deny-by-default policy filters the candidate set on clearance and group membership, so unauthorised documents are never scored, cited or passed to a model.
- **Hash-chains every action** — ingest and query events are appended to a JSONL log where each entry commits to the previous hash. Edits and deletions break the chain and `verify()` reports the entry.
- **Stays inspectable** — standard library only, no services, no vector database. It runs in an air-gapped environment and you can read every line in an afternoon.

## The governed path

```
document ──► redact ──► index
                            │
question ──► redact ──► policy gate ──► rank ──► compose ──► answer + citations
                            │                                   │
                            └──────────► audit log (hash chain) ◄┘
```

## Demo

```console
$ python examples/demo.py
ingest retention-policy   [internal] redactions=0
ingest escalation-guide   [internal] redactions=2
ingest board-minutes      [restricted] redactions=0

analyst answer: Answer grounded in: retention-policy, escalation-guide.
withheld from analyst: 1 document(s)

director answer: Answer grounded in: board-minutes.

audit entries verified: 8
```

The analyst and the director ask the same questions against the same corpus and get different answers, because the gate runs before retrieval.

## Design notes

- **Deny by default.** A missing clearance is a denial, not an allow.
- **Redaction is deterministic.** The same input yields the same placeholders, so audit entries stay comparable over time.
- **The chain is the evidence.** Each record hashes its predecessor; tampering is detectable without a trusted third party.
- **The model is out of scope.** `GovernancePipeline._compose` is a stub. Swap it for a model call; nothing else changes.

## This is not

- A production document store, embeddings service or LLM client
- A substitute for IAM — the policy scores access decisions, it does not grant identity
- A benchmark of answer quality; see the eval harness in the roadmap

## Quickstart

```bash
python -m pip install pytest
python -m pytest            # 11 tests
python examples/demo.py     # end-to-end demonstration
```

## Licence

MIT
