# Fingerprint Engine

Design document. Implementation in Phase 2.

## Approach

Banner grabbing + protocol-specific probes. For each open port, we:

1. Attempt a banner grab (connect, read first response)
2. Send protocol-specific probes based on port number heuristics
3. Match response against signature database (`signatures.json`)
4. Generate a CPE string from the match

## Why not just use nmap service detection?

Nmap's `-sV` is solid but slow and not easily customizable. We want to:
- Add custom signatures for niche services
- Control probe parallelism with asyncio
- Get confidence scores (nmap gives binary match/no-match)
- Store raw responses for signature improvement

## Trade-offs

- More code to maintain vs. relying on nmap -sV
- Signature database needs manual curation
- False positive rate depends entirely on signature quality
