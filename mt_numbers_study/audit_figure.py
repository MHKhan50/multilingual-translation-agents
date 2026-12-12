"""Figure: hand audit of flagged machine-translation outputs, and the estimated number-error rate."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

T = pd.read_csv("mt_numbers_study/results/audit_summary.csv")
cats = [("E", "Number dropped, changed or invented", "#d62728"),
        ("H", "Paragraph number invented", "#f2c12e"),
        ("B", "Written in words or converted", "#7cc47c"),
        ("C", "Format the check misreads", "#1f5fbf"),
        ("N", "Garbled source", "#9e9e9e")]
x = np.arange(len(T)); b = np.zeros(len(T))
fig, ax = plt.subplots(1, 2, figsize=(12, 4.4), gridspec_kw={"width_ratios": [3, 2]})
for c, lab, col in cats:
    ax[0].bar(x, T[c], 0.62, bottom=b, color=col, label=lab, edgecolor="white"); b += T[c].to_numpy()
ax[0].set_xticks(x); ax[0].set_xticklabels([f"{g}\n(n={n})" for g, n in zip(T.lang, T.audited)])
ax[0].set_ylim(0, 1); ax[0].set_ylabel("Share of audited flags"); ax[0].set_title("What the flags on OPUS-MT output are")
ax[0].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, -0.15), ncol=3)
ax[1].bar(x, T.est_mt_number_error_rate, 0.6, color="#d62728", edgecolor="white")
for i, v in enumerate(T.est_mt_number_error_rate):
    ax[1].text(i, v + 0.01, f"{v:.0%}", ha="center", fontsize=9)
ax[1].set_xticks(x); ax[1].set_xticklabels(T.lang); ax[1].set_ylim(0, 0.75)
ax[1].set_title("Estimated sentences with a real number error")
for a in ax:
    a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", alpha=0.3)
fig.tight_layout(); fig.savefig("mt_numbers_study/results/mt_audit.png", dpi=160)
