"""
Classical Key Agreement Simulation
Coursework 2 - Exploring Classical and Quantum Approaches to Key Agreement
Government Agency X: 500 km link, 30% packet loss simulation

Simulates and compares:
  1. Diffie-Hellman (DH)  - 2048-bit
  2. Elliptic Curve DH (ECDH) - P-256

Measures: latency, bandwidth, packet loss impact, key size
"""

import time
import os
import random
import statistics
import csv
from cryptography.hazmat.primitives.asymmetric import dh, ec
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend

# Constants 
LINK_DISTANCE_KM   = 500
SPEED_OF_LIGHT_KM  = 200_000   # ~200,000 km/s in fibre
BASE_PROPAGATION_MS = (LINK_DISTANCE_KM / SPEED_OF_LIGHT_KM) * 1000  # ~2.5 ms
PACKET_LOSS_RATE   = 0.30       # 30% loss
NUM_TRIALS         = 20         # repetitions per protocol
MAX_RETRIES        = 10         # max retransmissions before failure

SEPARATOR = "=" * 65


#  Network Simulation

def simulate_transmission(payload_bytes: int) -> dict:
    """
    Simulates sending payload_bytes over the 500 km link.
    Applies propagation delay + random jitter + 30% packet loss with retry.
    Returns: {success, attempts, total_latency_ms, bytes_sent}
    """
    attempts = 0
    total_latency_ms = 0
    total_bytes = 0

    while attempts < MAX_RETRIES:
        attempts += 1
        # Propagation delay + random jitter (0–5 ms)
        latency = BASE_PROPAGATION_MS + random.uniform(0, 5)
        total_latency_ms += latency
        total_bytes += payload_bytes

        # 30% chance packet is dropped
        if random.random() >= PACKET_LOSS_RATE:
            return {
                "success": True,
                "attempts": attempts,
                "total_latency_ms": round(total_latency_ms, 3),
                "bytes_sent": total_bytes,
            }

    return {
        "success": False,
        "attempts": attempts,
        "total_latency_ms": round(total_latency_ms, 3),
        "bytes_sent": total_bytes,
    }


def key_exchange_over_link(pub_key_bytes: int) -> dict:
    """
    A DH/ECDH handshake requires 2 transmissions:
      Round 1 – Alice sends her public key → Bob
      Round 2 – Bob  sends his  public key → Alice
    Returns combined stats.
    """
    r1 = simulate_transmission(pub_key_bytes)   # Alice → Bob
    r2 = simulate_transmission(pub_key_bytes)   # Bob   → Alice

    return {
        "success": r1["success"] and r2["success"],
        "attempts": r1["attempts"] + r2["attempts"],
        "total_latency_ms": round(r1["total_latency_ms"] + r2["total_latency_ms"], 3),
        "bytes_sent": r1["bytes_sent"] + r2["bytes_sent"],
    }


#  Protocol Runners 

def run_dh_trial() -> dict:
    """Generate DH-2048 key pair, measure key size and crypto time."""
    params = dh.generate_parameters(generator=2, key_size=2048,
                                    backend=default_backend())
    t0 = time.perf_counter()
    private_key = params.generate_private_key()
    public_key  = private_key.public_key()
    crypto_ms   = (time.perf_counter() - t0) * 1000

    pub_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return {"crypto_ms": round(crypto_ms, 3), "pub_key_size": len(pub_bytes)}


def run_ecdh_trial() -> dict:
    """Generate ECDH P-256 key pair, measure key size and crypto time."""
    t0 = time.perf_counter()
    private_key = ec.generate_private_key(ec.SECP256R1(), default_backend())
    public_key  = private_key.public_key()
    crypto_ms   = (time.perf_counter() - t0) * 1000

    pub_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return {"crypto_ms": round(crypto_ms, 3), "pub_key_size": len(pub_bytes)}


#  Main Simulation 

def run_simulation(protocol_name: str, trial_fn) -> dict:
    """Run NUM_TRIALS for a protocol, collect all metrics."""
    print(f"\n[{protocol_name}] Running {NUM_TRIALS} trials...")

    crypto_times, latencies, bandwidths = [], [], []
    successes, failures = 0, 0
    total_attempts = []

    for i in range(NUM_TRIALS):
        trial = trial_fn()
        crypto_ms    = trial["crypto_ms"]
        pub_key_size = trial["pub_key_size"]

        net = key_exchange_over_link(pub_key_size)

        if net["success"]:
            successes += 1
            total_latency = crypto_ms + net["total_latency_ms"]
            crypto_times.append(crypto_ms)
            latencies.append(total_latency)
            bandwidths.append(net["bytes_sent"])
            total_attempts.append(net["attempts"])
            status = "OK"
        else:
            failures += 1
            status = "FAIL"

        print(f"  Trial {i+1:02d}: crypto={crypto_ms:.2f}ms | "
              f"net_latency={net['total_latency_ms']:.2f}ms | "
              f"bytes={net['bytes_sent']} | attempts={net['attempts']} | {status}")

    print(f"\n  {'─'*50}")
    print(f"  Public key size : {trial['pub_key_size']} bytes")
    print(f"  Successes       : {successes}/{NUM_TRIALS}")
    print(f"  Failures        : {failures}/{NUM_TRIALS}")

    if latencies:
        print(f"  Avg crypto time : {statistics.mean(crypto_times):.3f} ms")
        print(f"  Avg total latency: {statistics.mean(latencies):.3f} ms")
        print(f"  Avg bytes sent  : {statistics.mean(bandwidths):.0f} bytes")
        print(f"  Avg tx attempts : {statistics.mean(total_attempts):.2f}")

    return {
        "protocol": protocol_name,
        "pub_key_size_bytes": trial["pub_key_size"],
        "successes": successes,
        "failures": failures,
        "avg_crypto_ms": round(statistics.mean(crypto_times), 3) if crypto_times else None,
        "avg_total_latency_ms": round(statistics.mean(latencies), 3) if latencies else None,
        "avg_bytes_sent": round(statistics.mean(bandwidths), 1) if bandwidths else None,
        "avg_tx_attempts": round(statistics.mean(total_attempts), 2) if total_attempts else None,
        "success_rate_pct": round(successes / NUM_TRIALS * 100, 1),
    }


# CSV Export 

def save_csv(results: list, path: str):
    keys = results[0].keys()
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(results)
    print(f"\n  Results saved → {path}")


# Summary Table

def print_summary(results: list):
    print(f"\n{SEPARATOR}")
    print("  SUMMARY COMPARISON TABLE")
    print(SEPARATOR)
    header = f"{'Metric':<28} {'DH-2048':>14} {'ECDH-P256':>14}"
    print(header)
    print("─" * 58)

    dh_r   = next(r for r in results if "DH-2048" in r["protocol"])
    ecdh_r = next(r for r in results if "ECDH"    in r["protocol"])

    rows = [
        ("Public key size (bytes)", "pub_key_size_bytes"),
        ("Avg crypto time (ms)",    "avg_crypto_ms"),
        ("Avg total latency (ms)",  "avg_total_latency_ms"),
        ("Avg bytes sent",          "avg_bytes_sent"),
        ("Avg TX attempts",         "avg_tx_attempts"),
        ("Success rate (%)",        "success_rate_pct"),
    ]

    for label, key in rows:
        dv = dh_r.get(key)
        ev = ecdh_r.get(key)
        print(f"  {label:<28} {str(dv):>14} {str(ev):>14}")

    print(SEPARATOR)
    print("\n  INTERPRETATION")
    print("  • ECDH uses a far smaller public key (~91 bytes vs ~450")
    print("    bytes for DH-2048), reducing bandwidth per handshake.")
    print("  • ECDH is also faster to compute (lower crypto_ms).")
    print("  • Both protocols are affected equally by 30% packet loss;")
    print("    retransmissions increase average bandwidth usage.")
    print("  • Over a 500 km link with 30% loss, expect ~1.4x more")
    print("    bytes transmitted due to retransmissions on average.")
    print("  • For Agency X's 50-year requirement, ECDH P-256 is")
    print("    efficient but may need upgrading to P-384/P-521 or")
    print("    a post-quantum algorithm given quantum threats.")
    print(SEPARATOR)


#  Entry Point 

def main():
    random.seed(42)   # reproducible results

    print(SEPARATOR)
    print("  CLASSICAL KEY AGREEMENT SIMULATION")
    print("  Government Agency X — 500 km link, 30% packet loss")
    print(f"  Propagation delay: {BASE_PROPAGATION_MS:.2f} ms (base)")
    print(f"  Trials per protocol: {NUM_TRIALS}")
    print(SEPARATOR)

    # Pre-generate DH parameters once (expensive) to keep trial timing fair
    print("\n[Setup] Generating DH-2048 parameters (this may take a moment)")
    dh_params = dh.generate_parameters(generator=2, key_size=2048,
                                       backend=default_backend())

    def dh_trial():
        t0 = time.perf_counter()
        priv = dh_params.generate_private_key()
        pub  = priv.public_key()
        ms   = (time.perf_counter() - t0) * 1000
        b    = pub.public_bytes(serialization.Encoding.PEM,
                                serialization.PublicFormat.SubjectPublicKeyInfo)
        return {"crypto_ms": round(ms, 3), "pub_key_size": len(b)}

    results = []
    results.append(run_simulation("DH-2048",   dh_trial))
    results.append(run_simulation("ECDH-P256", run_ecdh_trial))

    print_summary(results)

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "classical_latency_results.csv")
    save_csv(results, out_path)


if __name__ == "__main__":
    main()
