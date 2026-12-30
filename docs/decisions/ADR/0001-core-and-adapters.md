# ADR-0001: Standard-library Python core with thin adapters

Date: 2026-12-30. Status: proposed. Deciders: Agent 01 (from the directive and master plan).

## Context
The product must run on Windows and POSIX, from several agent hosts, and partly without
Python. Upstream is prompts plus loose scripts.

## Decision
`aa_core` uses Python 3.10+ and the standard library only, behind one `aa` CLI. Prompts stay
usable without it. Host-specific files live in `adapters/`. Visual tools are optional extras.

## Alternatives considered
- Longer prompt only: no verification or memory.
- Third-party stack (vector DB, ML libraries): install and maintenance cost with no shown gain.
- MCP server as the core: ties use to MCP-capable hosts; it can be an adapter later.

## Consequences
Portable and inspectable. Similarity stays simple (no embeddings) until a benchmark justifies
more.
