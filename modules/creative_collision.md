# Creative collision

Transfer how something works from another field. Borrow relations, not imagery.

## Procedure

1. **Describe the problem as relations.** Write 2 to 6 triples `[subject, relation, object]`
   using: causes, constrains, blocks, enables, transforms, contains, precedes, depends_on,
   feeds_back, competes_with, signals, selects.
2. **Find a source.** `aa collision suggest --problem-json problem.json`, or bring your own
   field with 3 or more relations.
3. **Map node to node.** Each source part gets one problem part, or becomes a new part.
4. **Name what it adds.** The useful output is a relation the problem did not have.
5. **Substitution test.** Another field giving the same addition means the choice of field
   carried nothing; describe the source in finer relations or drop it.
6. **Rupture test.** Write two places where the analogy stops applying.
7. **Check.** `aa collision check --proposal-json proposal.json`
8. **Project back** as a concrete change in the original domain, in its own words, and test
   it against the brief.

## Proposal file

```json
{
  "source_domain": "railway_signalling",
  "problem_relations": [["load", "signals", "status"], ["status", "constrains", "intake"]],
  "source_relations": [["occupancy", "signals", "gate"], ["gate", "constrains", "entry"], ["entry", "causes", "occupancy"]],
  "breakpoints": ["Requests can be split while trains cannot", "A late release here costs money, not safety"]
}
```

## Reading the verdict

`structural_candidate` means worth a human look. It does not mean the relations are true, the
idea is good, or nobody has done it. `rejected_*`, `incomplete` and `insufficient_evidence`
list their reasons. If no tool can run, apply the steps by hand and say the check was manual.
