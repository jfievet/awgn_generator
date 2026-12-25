import csv
import numpy as np
import matplotlib.pyplot as plt

CSV_FILE = "awgn_histogram_20261225_164800.csv"

# ---------------------------------------------------------
# Read histogram
# ---------------------------------------------------------

centers = []
counts = []
widths = []

with open(CSV_FILE, "r") as f:
    reader = csv.DictReader(f)

    for row in reader:
        lower = float(row["lower_edge"])
        upper = float(row["upper_edge"])
        count = int(row["count"])

        centers.append((lower + upper) / 2)
        widths.append(upper - lower)
        counts.append(count)

x = np.array(centers, dtype=np.float64)
counts = np.array(counts, dtype=np.int64)
widths = np.array(widths, dtype=np.float64)

N = np.sum(counts)

if N == 0:
    raise RuntimeError("Empty histogram")

# ---------------------------------------------------------
# Statistical moments
# ---------------------------------------------------------

mean = np.sum(counts * x) / N

variance = np.sum(counts * (x - mean)**2) / N

std_dev = np.sqrt(variance)

skewness = (
    np.sum(counts * (x - mean)**3)
    / N / std_dev**3
)

kurtosis = (
    np.sum(counts * (x - mean)**4)
    / N / variance**2
)

excess_kurtosis = kurtosis - 3

variance_error = (variance - 1) * 100

variance_uncertainty = np.sqrt(2 / N)

snr_error_db = -10 * np.log10(variance)

# ---------------------------------------------------------
# Display results
# ---------------------------------------------------------

print("\nAWGN STATISTICAL ANALYSIS")
print("=" * 60)

print(f"Samples          : {N:,}")
print(f"Mean             : {mean:+.9f}")
print(f"Variance         : {variance:.9f}")
print(f"Std deviation    : {std_dev:.9f}")
print(f"Skewness         : {skewness:+.9f}")
print(f"Kurtosis         : {kurtosis:.9f}")
print(f"Excess kurtosis  : {excess_kurtosis:+.9f}")

print("-" * 60)

print(f"Variance error   : {variance_error:+.6f} %")
print(f"SNR error        : {snr_error_db:+.6f} dB")
print(f"Variance sigma   : {variance_uncertainty:.9f}")

print("=" * 60)

# ---------------------------------------------------------
# Probability density
# ---------------------------------------------------------

pdf_measured = counts / (N * widths)

pdf_theoretical = (
    np.exp(-x**2 / 2) / np.sqrt(2 * np.pi)
)

# ---------------------------------------------------------
# Linear scale
# ---------------------------------------------------------

plt.figure(figsize=(12, 6))

plt.bar(
    x,
    pdf_measured,
    width=widths,
    alpha=0.6,
    label="FPGA AWGN"
)

plt.plot(
    x,
    pdf_theoretical,
    linewidth=1.5,
    label="Ideal Gaussian"
)

plt.xlabel("Amplitude")
plt.ylabel("Probability density")
plt.title(f"AWGN distribution - {N:,} samples")
plt.grid(True, alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig("awgn_linear.png", dpi=150)

# ---------------------------------------------------------
# Logarithmic scale
# ---------------------------------------------------------

plt.figure(figsize=(12, 6))

valid = counts > 0

plt.semilogy(
    x[valid],
    pdf_measured[valid],
    ".",
    markersize=3,
    label="FPGA AWGN"
)

plt.semilogy(
    x,
    pdf_theoretical,
    linewidth=1.5,
    label="Ideal Gaussian"
)

plt.xlabel("Amplitude")
plt.ylabel("Probability density (log scale)")
plt.title(f"AWGN tails - {N:,} samples")
plt.grid(True, which="both", alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig("awgn_log.png", dpi=150)

plt.show()