# Risk Model

Design document. Implementation in Phase 4.

## Core idea

Risk = P(exploitable) × P(impact) × 100

Both probabilities are derived from observable signals, then updated via Bayes' theorem when new scan data arrives.

## P(exploitable) factors

- CVSS base score of matched CVEs
- Whether a known exploit exists in the wild
- Whether a patch is available (unpatched = higher risk)
- Service exposure (internet-facing vs internal)
- Fingerprint confidence (low confidence = discount the score)

## P(impact) factors

- Host data sensitivity rating (user-configurable 0-1)
- Number of open ports (more surface = more impact potential)
- OS type (some are historically more vulnerable)

## Bayesian update

When a host is scanned again, the previous score becomes the prior. New evidence (port changes, new CVEs, patched services) updates the posterior. This means:
- A host that's consistently vulnerable gets a higher score over time
- A host that gets patched sees its score decrease gradually, not instantly
- New hosts start with a neutral prior (0.5)

## Why Bayesian over simple scoring?

Simple scoring resets every scan. That loses temporal context. A host that's been vulnerable for 6 months is more concerning than one that just appeared — the Bayesian approach captures that naturally.
