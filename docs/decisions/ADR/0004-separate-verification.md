# ADR-0004: Verification is a separate pass from generation

Date: 2026-12-30. Status: proposed. Deciders: Agent 01 (from the directive).

## Context
Upstream names stock cliches inside the generating prompt. The master plan argues this can
prime the very words to avoid; this repository has not measured it.

## Decision
Generation code never reads `data/meta_cliche_rules.json`. Detection runs afterwards on
candidates.

## Alternatives considered
- Ban list in the generating prompt: simpler, with the suspected rebound risk.

## Consequences
Rules can grow without touching generation. A rejected candidate costs another round. The
benefit is a hypothesis for the benchmark to test.
