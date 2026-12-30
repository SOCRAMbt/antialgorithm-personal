# Skills audit (2026-12-30)

Search tool: `npx skills find`. The FindSkills MCP was not present. findskills.org itself was not queried.

## Queries and top results

| Query | Top result (installs) |
|---|---|
| software architecture | softaworks/agent-toolkit@c4-architecture (4.5K) |
| python testing | wshobson/agents@python-testing-patterns (45.1K) |
| creative problem solving | davila7/claude-code-templates@scientific-brainstorming (1.1K) |
| red team evaluation | briiirussell/cybersecurity-skills@ai-risk-management (546) |
| agent memory privacy | rohitg00/agentmemory@forget (15.7K) |
| design system accessibility | anthropics/knowledge-work-plugins@design-system (5.5K) |
| copywriting naming | samber/cc-skills@technical-article-writer (5.7K) |
| llm benchmark evaluation | amd/skills@magpie-kernel-evaluator (2.2K) |
| agencyagentcreator | not found in the catalogue; `agency-agent-creator` is installed locally and was loaded |

## Decision

No new skill installed: already-installed skills cover all seven roles, so nothing unaudited is added.
Their contents and versions have NOT been re-audited in this run.

| Agent | Assigned installed skills |
|---|---|
| `aa-architect` | `ecc:codebase-onboarding`, `ecc:code-tour`, `ecc:architecture-decision-records`, `spec-driven-development`, `documentation-lookup` |
| `aa-divergence` | `brainstorming`, `discovering-unknowns`, `hypothesis-generation`, `research-methodology`, `property-based-testing` |
| `aa-novelty` | `scientific-critical-thinking`, `agent-eval`, `llm-council`, `property-based-testing`, `experimental-design` |
| `aa-memory` | `ecc:recursive-decision-ledger`, `event-sourcing`, `security-and-hardening`, `test-driven-development`, `ecc:python-patterns` |
| `aa-artux` | `accessibility`, `design-systems-tokens`, `ui-ux-design`, `design-review`, `frontend-design` |
| `aa-language` | `ecc:brand-voice`, `humanizer:humanizer`, `ecc:article-writing`, `brand-guidelines`, `ecc:regex-vs-llm-structured-text` |
| `aa-validation` | `test-driven-development`, `pytest-coverage`, `statistical-analysis`, `statistical-power`, `ecc:eval-harness` |

## After the run

Agents loaded their assigned skills. `llm-council` was loaded and not run (needs subagents). `brand-guidelines` proved irrelevant (Anthropic visual styling). `design-review` screenshot step did not apply.
