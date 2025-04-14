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

## P(impact)

Estimates the severity of consequences if exploitation succeeds.

### Formula

```
max_weight = max(service_weight for each fingerprinted service)
P(impact) = clamp(max_weight \u00d7 data_sensitivity \u00d7 1.5, 0.0, 1.0)
```

### Service weight table

| Category   | Weight | Examples |
|-----------|--------|----------|
| database  | 0.9    | MySQL, PostgreSQL, MongoDB, MariaDB, Oracle |
| web_app   | 0.7    | nginx, Apache, Tomcat, IIS, Caddy |
| cache     | 0.6    | Redis, Memcached |
| mail      | 0.5    | Postfix, Exim, Dovecot |
| monitoring| 0.5    | Prometheus, Grafana, Zabbix |
| ssh       | 0.4    | OpenSSH, Dropbear |
| static    | 0.3    | vsftpd, ProFTPd |
| unknown   | 0.5    | Unrecognized service \u2014 moderate assumption |

The weights reflect typical data exposure. A compromised database usually means stolen credentials, PII, or financial data. A compromised static file server is annoying but rarely catastrophic.

### data_sensitivity

User-configurable value from 0.0 to 1.0 on each host. A development VM running test data might be 0.2. A production database holding customer PII should be 0.9+. Defaults to 0.5 if unset.

### Worked example

Host runs MySQL (weight 0.9) and nginx (weight 0.7), data_sensitivity = 0.8:

```
max_weight = 0.9 (from MySQL)
P(impact) = clamp(0.9 \u00d7 0.8 \u00d7 1.5, 0, 1) = clamp(1.08, 0, 1) = 1.0
```

Same host but data_sensitivity = 0.3:

```
P(impact) = clamp(0.9 \u00d7 0.3 \u00d7 1.5, 0, 1) = clamp(0.405, 0, 1) = 0.405
```

## Bayesian updating

### Why

Simple scoring resets every scan \u2014 a host that's been vulnerable for six months gets the same score as one that just appeared. That's wrong. Persistent risk is worse than transient risk.

### How

When a host already has a RiskScore from a previous scan, we use it as a prior:

```
posterior = (weight \u00d7 new_evidence) + ((1 - weight) \u00d7 prior)
```

`weight` is 0.7 \u2014 new evidence dominates, but the prior still anchors the result. This means:

- A host that keeps scoring high will gradually increase
- A host that gets patched will decrease, but not instantly crash to zero
- Score stability increases with more data points

### Worked example: 3 scans of the same host

Internet-facing nginx with CVSS 7.5, exploit available, data_sensitivity 0.7:

```
Scan 1 (no prior):
  P(exploit) = 0.7,  P(impact) = 0.735
  raw = 0.7 \u00d7 0.735 \u00d7 100 = 51.45
  score = 51.45 (no prior to update from)

Scan 2 (prior = 51.45):
  raw = 51.45 (same conditions)
  posterior = 0.7 \u00d7 51.45 + 0.3 \u00d7 51.45 = 51.45
  score = 51.45 (converged \u2014 same evidence produces same result)

Scan 3 \u2014 now patch_available=True:
  P(exploit) = 0.7 \u00d7 0.7 \u00d7 1.0 = 0.49
  raw = 0.49 \u00d7 0.735 \u00d7 100 = 36.02
  posterior = 0.7 \u00d7 36.02 + 0.3 \u00d7 51.45 = 25.21 + 15.44 = 40.65
  score = 40.65 (dropped, but prior keeps it above raw)
```

The prior acts as drag \u2014 it prevents wild swings from scan to scan while still responding to real changes.

## Sensitivity analysis

How much does changing a single factor move the score? (Baseline: CVSS 7.5, internet, no exploit, no patch, web_app, sensitivity 0.7)

| Change | Score delta | Direction |
|--------|------------|-----------|
| CVSS 7.5 \u2192 9.8 | +16 | \u2191 |
| CVSS 7.5 \u2192 4.0 | -18 | \u2193 |
| exploit_available: false \u2192 true | +21 | \u2191 |
| patch_available: false \u2192 true | -16 | \u2193 |
| exposure: internet \u2192 internal | -50% | \u2193 |
| service: web_app \u2192 database | +29% | \u2191 |
| service: web_app \u2192 static | -57% | \u2193 |
| data_sensitivity: 0.7 \u2192 1.0 | +28% | \u2191 |
| data_sensitivity: 0.7 \u2192 0.2 | -71% | \u2193 |

Exposure and data_sensitivity are the biggest levers. This is intentional \u2014 context matters more than raw CVSS.

## Alternatives considered

### CVSS alone

Just sort by highest CVSS. Problems: no context (exposure, service type, data value), no temporal memory, doesn't aggregate multiple CVEs meaningfully.

### EPSS (Exploit Prediction Scoring System)

FIRST's probability model for exploitation likelihood. Good concept, but: requires external API dependency, updates on its own schedule (not ours), and doesn't factor in our deployment context. We use a similar probability approach but with local signals.

### Attack surface scoring

Count open ports, weight by service type. Covers breadth but ignores depth \u2014 a single port running an unpatched database with a known exploit is worse than 50 ports running current versions. Our model considers both through P(exploit) \u00d7 P(impact).

### Pure Bayesian network

Full graphical model with conditional dependencies between all factors. Theoretically more accurate, practically a nightmare to tune with limited data. We use Bayesian updating for temporal smoothing but keep the core model as a simple product \u2014 it's interpretable and the factors are orthogonal enough that independence is a reasonable assumption.

## Limitations

Things this model does not capture:

- **Lateral movement potential**: A compromised DMZ host that can reach internal databases is more dangerous than one that can't. We'd need network topology data to model this.
- **Credential reuse**: A compromised SSH key might unlock 30 other hosts. We don't track credential relationships.
- **Business logic risks**: SQL injection on a payment endpoint is worse than SQL injection on a blog search. We classify by service type, not endpoint function.
- **Active exploitation signals**: We don't integrate threat intel feeds. A CVE being actively exploited in the wild right now should score higher than one with a theoretical PoC from 2019.
- **Compensating controls**: Hosts behind a WAF, IDS, or network segmentation should score lower. We don't know about these.
- **Multi-CVE interaction**: Two medium-severity CVEs that chain together can be worse than one critical. We use the worst CVE as the primary signal, which undercounts chaining.

## References

- [CVSS v3.1 Specification](https://www.first.org/cvss/v3.1/specification-document) \u2014 Base metric definitions and scoring formula
- [EPSS Model](https://www.first.org/epss/) \u2014 FIRST's exploit prediction approach, conceptual influence
- Bayesian inference: Gelman et al., *Bayesian Data Analysis* \u2014 general framework for prior/posterior updating
- [NVD API 2.0](https://nvd.nist.gov/developers/vulnerabilities) \u2014 CVE data source for P(exploitable) inputs
