# ADR 0005: Prefer uv for dependency evaluation and reproducible environments

Status: Accepted 2026-12-09 as the owner's preferred workflow direction. Tool version, manifests, locks and compatibility are unverified; adoption execution is pending. No installation is authorized by this ADR.

## Context and concept

Dependency management combines environment isolation, version resolution, locking and controlled installation. PipeSentinel needs reproducible backend/CI builds without coupling the backend to Airflow, experiments or future AI graphs. The owner must learn and perform significant setup independently.

## Decision and operation

Prefer uv with standard project metadata and a committed lock per independently managed environment after evaluation. Pin the tool in automation, use locked synchronization, review upgrades and disable automatic runtime downloads when provisioning is not authorized. No manifest or lock exists yet. Exact ranges, build backend, uv version and runtime remain provisional. See [dependency policy](../dependency-policy.md).

## Industry use, alternatives and fit

Teams use resolved, reviewed dependency graphs to reduce environment differences. pip/venv teaches standard mechanics but needs a locking policy; pip-tools provides transparent compiled requirements; Poetry integrates project/environment/packaging workflows. uv provides one preferred interface, with tool-version and automatic-action behavior to manage. No measured speed or compatibility advantage is claimed.

Benefits are consistency and reviewable locks. Limitations include tool-specific lock format, platform markers, native artifacts and the fact that locks do not prove correctness or supply-chain safety. Independent manifests avoid an oversized graph; imported optional components must still be tested in their actual runtime.

## Verification and revisit

The owner performs authorized resolution/import/integration checks under the learning policy. Keep Python ADR Proposed until evidence exists. Reconsider uv if platform, security, maintenance or interoperability requirements justify another workflow; do not create conflicting lock sources.
