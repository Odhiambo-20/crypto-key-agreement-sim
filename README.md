# crypto-key-agreement-sim

Simulation code for Coursework 2: *Exploring Classical and Quantum Approaches to Key Agreement*
School of Computer Science and Mathematics

---

## Overview

This repository contains two Python simulations produced as original empirical evidence for a technical-policy report advising Government Agency X on a long-term confidential messaging solution. The agency operates a classified link between two data centres 500 km apart, subject to 30% packet loss, and requires 50-year confidentiality against post-quantum threats.

---

## Repository Structure

```
crypto-key-agreement-sim/
│
├── classical_simulation.py       # DH-2048 vs ECDH-P256 over 500 km lossy link
├── bb84_simulation.py            # BB84 QKD with and without eavesdropper
│
├── outputs/
│   ├── classical_latency_results.csv
│   └── bb84_error_rates.csv
│
└── README.md
```

---

## Scripts

### `classical_simulation.py`

Simulates two classical key agreement protocols — Diffie-Hellman (DH-2048) and Elliptic Curve Diffie-Hellman (ECDH-P256) — over a modelled 500 km fibre link with 30% packet loss, 2.5 ms base propagation delay, and up to 5 ms random jitter.

**Measures per protocol (20 trials):**
- Public key size (bytes)
- Average cryptographic computation time (ms)
- Average total handshake latency (ms)
- Average bytes transmitted including retransmissions
- Average transmission attempts per exchange
- Success rate

**Key results:**

| Metric | DH-2048 | ECDH-P256 |
|--------|---------|-----------|
| Public key size | 800 bytes | 178 bytes |
| Avg crypto time | 1.717 ms | 0.032 ms |
| Avg total latency | 17.567 ms | 14.338 ms |
| Avg bytes sent | 2,482 | 525 |
| Success rate | 100% | 100% |

---

### `bb84_simulation.py`

Simulates the BB84 Quantum Key Distribution protocol across five scenarios, varying the presence of an eavesdropper (Eve) and channel loss rate. Runs 20 sessions of 200 photons each per scenario.

**Scenarios:**
1. No Eve, no loss (ideal baseline)
2. No Eve, 30% channel loss
3. Eve intercepts 100% of photons, no loss
4. Eve intercepts 100% of photons, 30% loss
5. Eve intercepts 50% of photons, 30% loss

**Key results:**

| Scenario | Avg QBER | Key Yield | Secure Rate |
|----------|----------|-----------|-------------|
| No Eve, No Loss | 0.00% | 48.9% | 100% |
| No Eve, 30% Loss | 0.00% | 34.4% | 100% |
| Eve (100%), No Loss | 24.27% | 50.2% | 0% |
| Eve (100%), 30% Loss | 26.47% | 34.5% | 0% |
| Eve (50%), 30% Loss | 12.62% | 35.7% | 35% |

QBER threshold for session abort: **11%** (Bennett & Brassard, 1984)

---

## Requirements

```
Python 3.8+
cryptography
```

Install dependencies:

```bash
pip install cryptography
```

---

## Usage

```bash
# Run classical simulation
python3 classical_simulation.py

# Run BB84 simulation
python3 bb84_simulation.py
```

Results are saved as CSV files in the `outputs/` directory.

---

## Context

Both scripts were written as part of a coursework submission evaluating key agreement solutions for a government agency with the following constraints:

- 500 km inter-data-centre link with up to 30% packet loss
- 50-year confidentiality requirement
- Post-quantum threat resilience required
- Budget: £2M hardware, £150k/year operational
- Compliance with NCSC Post-Quantum Cryptography Guidance (2024)
