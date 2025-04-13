# Risk Model

## The problem with CVSS alone

CVSS gives you a severity number per-CVE. That's useful for a single vulnerability in isolation, but useless for answering "which of my 200 hosts should I patch first?" Two hosts can both have a CVSS 9.8 \u2014 but one is an internet-facing production database, the other is a test Redis instance on a VLAN. They're not equally dangerous.

What you actually need is **risk** \u2014 the combination of how likely something is to get exploited and how bad it would be if it did. CVSS covers the first part partially, ignores the second almost entirely, and doesn't accumulate knowledge over time.

## The model

```
Risk = P(exploitable) \u00d7 P(impact) \u00d7 100
```

Both probabilities live in [0, 1]. The final score lands in [0, 100].

When a host gets re-scanned, the previous score becomes a Bayesian prior. New scan evidence updates it. This means the model has memory \u2014 it doesn't just reset every scan cycle.

## P(exploitable)

Estimates the likelihood that an attacker could successfully exploit this host.

### Formula

```
base = worst_cvss / 10.0          # Normalize to [0, 1]

if exploit_available:
    base = min(base \u00d7 1.5, 1.0)   # Known exploit in the wild = big multiplier

if patch_available:
    base = base \u00d7 0.7             # Patch exists but not applied = moderate discount

base = base \u00d7 exposure_factor     # Network position matters

P(exploitable) = clamp(base, 0.0, 1.0)
```

### Exposure factors

| Exposure   | Multiplier | Rationale |
|-----------|------------|-----------|
| internet  | 1.0        | Anyone on earth can reach it |
| internal  | 0.5        | Requires network access first |
| unknown   | 0.75       | Assume moderate exposure |

### When there are no CVEs

If a host has services but no matched CVEs, P(exploitable) defaults to 0.1 \u2014 non-zero because absence of evidence isn't evidence of absence. There could be unindexed vulnerabilities, zero-days, or misconfigurations that CVE databases don't capture.

### Worked example

Host has nginx 1.24.0 matched to CVE-2023-44487 (CVSS 7.5, exploit available, patch available), internet-facing:

```
base = 7.5 / 10 = 0.75
exploit_available \u2192 0.75 \u00d7 1.5 = 1.125 \u2192 clamped to 1.0
patch_available   \u2192 1.0 \u00d7 0.7 = 0.7
exposure(internet)\u2192 0.7 \u00d7 1.0 = 0.7

P(exploitable) = 0.7
```

Same host but internal:

```
exposure(internal) \u2192 0.7 \u00d7 0.5 = 0.35
P(exploitable) = 0.35
```
