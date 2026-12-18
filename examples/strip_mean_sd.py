"""Example: your on-target plot rewritten with thesisplot (mean ± SD)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import thesisplot as tp

tp.use()

# --- replace with your data ------------------------------------------------
rng = np.random.default_rng(1)
df = pd.DataFrame({
    "Condition": ["Control"] * 12 + ["Dnd1 + Nanos3"] * 12,
    "OnTarget": np.r_[rng.normal(70, 8, 12), rng.normal(92, 4, 12)].clip(50, 100),
})
# ---------------------------------------------------------------------------

fig, ax = plt.subplots(figsize=tp.figsize(0.3, 2.4))  # 30 % of text width

stats = tp.strip_mean_sd(df, x="Condition", y="OnTarget", ax=ax)

ax.set_ylim(50, 105)
ax.set_xlabel("")
ax.set_ylabel("On target (%)")
ax.set_title("Induced PGCs")
tp.rotate_xticklabels(ax, 45)

tp.save(fig, "dnd-nos_induced-iPGCs_ectopicity")
print(stats)  # n, mean, SD per condition – for the figure legend
