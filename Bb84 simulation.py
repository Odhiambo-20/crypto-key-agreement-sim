"""
BB84 Quantum Key Distribution Simulation

Coursework 2 - Exploring Classical and Quantum Approaches to Key Agreement
Government Agency X: BB84 protocol with and without eavesdropper (Eve)

Simulates:
  1. Ideal BB84 (no Eve)        — expect ~0% QBER
  2. BB84 with Eve intercepting — expect ~25% QBER (theoretically)
  3. Effect of 30% channel loss on key yield

QBER = Quantum Bit Error Rate
"""

import random
import csv
import os
import statistics

SEPARATOR = "=" * 65

#  BB84 Core 

BASES = ['+', 'x']          # rectilinear (+) or diagonal (x)
BITS  = [0, 1]

def random_bits(n: int) -> list:
    return [random.choice(BITS) for _ in range(n)]

def random_bases(n: int) -> list:
    return [random.choice(BASES) for _ in range(n)]

def encode_photons(bits: list, bases: list) -> list:
    """
    Alice encodes each bit as a photon polarisation.
    + basis: 0 = horizontal (—), 1 = vertical (|)
    x basis: 0 = diagonal (/),   1 = anti-diagonal (\)
    """
    return list(zip(bits, bases))   # (bit, basis) pairs

def measure_photon(photon: tuple, basis: str) -> int:
    """
    Bob (or Eve) measures a photon in a chosen basis.
    Correct basis  → always get the right bit.
    Wrong basis    → 50/50 random result (quantum uncertainty).
    """
    bit, photon_basis = photon
    if basis == photon_basis:
        return bit                      # correct measurement
    else:
        return random.choice(BITS)      # random — wrong basis

def sift_keys(alice_bases: list, bob_bases: list,
              alice_bits: list, bob_bits: list) -> tuple:
    """Keep only positions where Alice and Bob used the same basis."""
    alice_key, bob_key, positions = [], [], []
    for i, (ab, bb) in enumerate(zip(alice_bases, bob_bases)):
        if ab == bb:
            alice_key.append(alice_bits[i])
            bob_key.append(bob_bits[i])
            positions.append(i)
    return alice_key, bob_key, positions

def calculate_qber(alice_key: list, bob_key: list,
                   sample_size: int = None) -> float:
    """
    Compare a sample of sifted key bits to detect errors.
    In practice Alice and Bob sacrifice a subset to check for Eve.
    """
    if not alice_key:
        return 0.0
    n = min(sample_size or len(alice_key), len(alice_key))
    errors = sum(a != b for a, b in zip(alice_key[:n], bob_key[:n]))
    return round(errors / n, 4)

def apply_channel_loss(photons: list, loss_rate: float) -> list:
    """Randomly drop photons to simulate 30% channel loss."""
    return [p for p in photons if random.random() > loss_rate]


# BB84 Without Eve 

def bb84_no_eve(n_bits: int, loss_rate: float = 0.0) -> dict:
    """Standard BB84: Alice → Bob, no eavesdropper."""
    # Step 1: Alice prepares
    alice_bits  = random_bits(n_bits)
    alice_bases = random_bases(n_bits)
    photons     = encode_photons(alice_bits, alice_bases)

    # Step 2: Channel (optional loss)
    if loss_rate > 0:
        survived_idx = [i for i in range(n_bits)
                        if random.random() > loss_rate]
        photons_recv  = [photons[i] for i in survived_idx]
        alice_bits_r  = [alice_bits[i] for i in survived_idx]
        alice_bases_r = [alice_bases[i] for i in survived_idx]
    else:
        photons_recv  = photons
        alice_bits_r  = alice_bits
        alice_bases_r = alice_bases

    # Step 3: Bob measures with random bases
    bob_bases = random_bases(len(photons_recv))
    bob_bits  = [measure_photon(p, b) for p, b in zip(photons_recv, bob_bases)]

    # Step 4: Sift
    alice_key, bob_key, _ = sift_keys(alice_bases_r, bob_bases,
                                       alice_bits_r, bob_bits)

    qber      = calculate_qber(alice_key, bob_key)
    key_yield = len(alice_key) / n_bits if n_bits > 0 else 0

    return {
        "n_sent": n_bits,
        "n_received": len(photons_recv),
        "sifted_key_len": len(alice_key),
        "key_yield": round(key_yield, 4),
        "qber": qber,
        "secure": qber < 0.11,   # QBER threshold ~11% (Bennett & Brassard)
    }


#  BB84 With Eve (Intercept-Resend Attack)

def bb84_with_eve(n_bits: int, loss_rate: float = 0.0,
                  eve_intercept_rate: float = 1.0) -> dict:
    """
    BB84 with Eve performing an intercept-resend attack.
    Eve intercepts `eve_intercept_rate` fraction of photons,
    measures in a random basis, and re-sends to Bob.
    This introduces ~25% QBER on intercepted bits.
    """
    # Step 1: Alice prepares
    alice_bits  = random_bits(n_bits)
    alice_bases = random_bases(n_bits)
    photons     = encode_photons(alice_bits, alice_bases)

    # Step 2: Eve intercepts
    eve_bases       = random_bases(n_bits)
    photons_after_eve = []
    eve_intercept_count = 0

    for i, photon in enumerate(photons):
        if random.random() < eve_intercept_rate:
            # Eve measures and re-encodes — disturbs quantum state
            eve_bit = measure_photon(photon, eve_bases[i])
            photons_after_eve.append((eve_bit, eve_bases[i]))
            eve_intercept_count += 1
        else:
            photons_after_eve.append(photon)

    # Step 3: Channel loss
    if loss_rate > 0:
        survived_idx  = [i for i in range(n_bits)
                         if random.random() > loss_rate]
        photons_recv  = [photons_after_eve[i] for i in survived_idx]
        alice_bits_r  = [alice_bits[i] for i in survived_idx]
        alice_bases_r = [alice_bases[i] for i in survived_idx]
    else:
        photons_recv  = photons_after_eve
        alice_bits_r  = alice_bits
        alice_bases_r = alice_bases

    # Step 4: Bob measures
    bob_bases = random_bases(len(photons_recv))
    bob_bits  = [measure_photon(p, b) for p, b in zip(photons_recv, bob_bases)]

    # Step 5: Sift
    alice_key, bob_key, _ = sift_keys(alice_bases_r, bob_bases,
                                       alice_bits_r, bob_bits)

    qber      = calculate_qber(alice_key, bob_key)
    key_yield = len(alice_key) / n_bits if n_bits > 0 else 0

    return {
        "n_sent": n_bits,
        "n_received": len(photons_recv),
        "eve_intercepted": eve_intercept_count,
        "sifted_key_len": len(alice_key),
        "key_yield": round(key_yield, 4),
        "qber": qber,
        "secure": qber < 0.11,
    }


#  Run Multiple Trials

def run_trials(label: str, trial_fn, n_trials: int, n_bits: int,
               loss_rate: float, **kwargs) -> dict:
    print(f"\n[{label}] {n_trials} trials × {n_bits} bits | "
          f"loss={int(loss_rate*100)}%")
    print(f"  {'Trial':<8} {'Sifted':<10} {'Yield':<10} "
          f"{'QBER':<10} {'Secure?'}")
    print("  " + "─" * 50)

    qbers, yields, sifted_lens = [], [], []
    secure_count = 0

    for i in range(n_trials):
        r = trial_fn(n_bits, loss_rate=loss_rate, **kwargs)
        qbers.append(r["qber"])
        yields.append(r["key_yield"])
        sifted_lens.append(r["sifted_key_len"])
        if r["secure"]:
            secure_count += 1
        status = " SECURE" if r["secure"] else " ABORT"
        print(f"  {i+1:<8} {r['sifted_key_len']:<10} "
              f"{r['key_yield']:<10} {r['qber']:<10} {status}")

    avg_qber   = round(statistics.mean(qbers), 4)
    avg_yield  = round(statistics.mean(yields), 4)
    avg_sifted = round(statistics.mean(sifted_lens), 1)

    print(f"\n  {'─'*50}")
    print(f"  Avg QBER        : {avg_qber:.4f} ({avg_qber*100:.2f}%)")
    print(f"  Avg key yield   : {avg_yield:.4f} ({avg_yield*100:.1f}% of sent bits)")
    print(f"  Avg sifted len  : {avg_sifted:.1f} bits")
    print(f"  Secure sessions : {secure_count}/{n_trials}")

    return {
        "scenario": label,
        "n_bits": n_bits,
        "loss_rate_pct": int(loss_rate * 100),
        "avg_qber_pct": round(avg_qber * 100, 2),
        "avg_key_yield_pct": round(avg_yield * 100, 1),
        "avg_sifted_bits": avg_sifted,
        "secure_sessions": secure_count,
        "total_trials": n_trials,
        "secure_rate_pct": round(secure_count / n_trials * 100, 1),
    }


#  Summary & CSV 

def print_summary(results: list):
    print(f"\n{SEPARATOR}")
    print("  BB84 SIMULATION — SUMMARY TABLE")
    print(SEPARATOR)
    fmt = f"  {{:<35}} {{:>10}} {{:>10}} {{:>12}}"
    print(fmt.format("Scenario", "Avg QBER%", "Yield%", "Secure Rate%"))
    print("  " + "─" * 68)
    for r in results:
        print(fmt.format(
            r["scenario"],
            f"{r['avg_qber_pct']}%",
            f"{r['avg_key_yield_pct']}%",
            f"{r['secure_rate_pct']}%",
        ))
    print(SEPARATOR)

    print("\n  INTERPRETATION")
    print("  • No Eve, no loss:  QBER ≈ 0% → all sessions secure.")
    print("  • No Eve, 30% loss: QBER stays ~0% but key yield drops")
    print("    by ~30% — fewer photons arrive to form the sifted key.")
    print("  • Eve present (100% intercept): QBER ≈ 25% — exceeds")
    print("    the 11% security threshold; sessions correctly aborted.")
    print("  • Eve + 30% loss: QBER still ≈ 25%; loss compounds the")
    print("    problem by reducing usable sifted key length further.")
    print("  • Mitigation for Agency X's 500 km / 30% loss link:")
    print("    deploy trusted-node QKD repeaters every ~100-150 km")
    print("    to restore photon count and maintain acceptable yield.")
    print(SEPARATOR)


def save_csv(results: list, path: str):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(f"\n  Results saved → {path}")


#  Entry Point

def main():
    random.seed(99)
    N_BITS   = 200    # photons per session
    N_TRIALS = 20     # sessions per scenario
    LOSS     = 0.30   # 30% channel loss (Agency X constraint)

    print(SEPARATOR)
    print("  BB84 QKD SIMULATION")
    print("  Government Agency X — 500 km link analysis")
    print(f"  Photons per session : {N_BITS}")
    print(f"  Sessions per scenario: {N_TRIALS}")
    print(f"  Channel loss rate   : {int(LOSS*100)}%")
    print(f"  QBER abort threshold: 11%")
    print(SEPARATOR)

    results = []

    # Scenario 1: Ideal — no Eve, no loss
    results.append(run_trials(
        "1. No Eve | No Loss",
        bb84_no_eve, N_TRIALS, N_BITS, loss_rate=0.0
    ))

    # Scenario 2: Realistic — no Eve, 30% loss
    results.append(run_trials(
        "2. No Eve | 30% Loss",
        bb84_no_eve, N_TRIALS, N_BITS, loss_rate=LOSS
    ))

    # Scenario 3: Attack — Eve intercepts everything, no loss
    results.append(run_trials(
        "3. Eve (100%) | No Loss",
        bb84_with_eve, N_TRIALS, N_BITS, loss_rate=0.0,
        eve_intercept_rate=1.0
    ))

    # Scenario 4: Worst case — Eve + 30% loss
    results.append(run_trials(
        "4. Eve (100%) | 30% Loss",
        bb84_with_eve, N_TRIALS, N_BITS, loss_rate=LOSS,
        eve_intercept_rate=1.0
    ))

    # Scenario 5: Partial Eve — intercepts 50% of photons
    results.append(run_trials(
        "5. Eve (50%) | 30% Loss",
        bb84_with_eve, N_TRIALS, N_BITS, loss_rate=LOSS,
        eve_intercept_rate=0.5
    ))

    print_summary(results)

    os.makedirs("outputs", exist_ok=True)
    save_csv(results, "outputs/bb84_error_rates.csv")



if __name__ == "__main__":
    main()
