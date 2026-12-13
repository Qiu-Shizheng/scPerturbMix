"""Matched-pair sensitivity analysis for OP3 drug responses.

Run python matched_drug_pairs.py beside Figure_Data_Fig6_OP3_pairs.zip.
Alternatively, pass the ZIP path as the first argument. Add --output results.csv
to save all matched comparisons. Requires NumPy, pandas and SciPy.

The common set retains pairs with defined scores for every method and metric.
Each deletion removes a compound and every pair involving that compound.
Pointwise intervals condition on the fitted predictions and the comparators
identified in the complete matched set. No models are refitted.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

MODEL = "scPerturbMix"
ARCHIVE = "Figure_Data_Fig6_OP3_pairs.zip"


def compare(archive):
    data = pd.read_csv(archive, keep_default_na=False, na_values=[""])
    a, b = data["Compound A"], data["Compound B"]
    compounds = sorted(set(a) | set(b))
    n = len(compounds)
    keys = {frozenset(pair) for pair in zip(a, b)}
    if len(keys) != len(data) or len(keys) != n * (n - 1) // 2 or (a == b).any():
        raise ValueError("Expected one row per unordered pair of different drugs.")

    scores = data.iloc[:, 4:].copy()
    scores.columns = pd.MultiIndex.from_tuples(
        [tuple(col.split(" | ")) for col in scores]
    )
    common = np.isfinite(scores).all(axis=1)
    if (n, len(data), int(common.sum())) != (127, 8001, 7995):
        raise ValueError("Unexpected compound or pair counts for the OP3 screen.")
    a, b, scores = a[common], b[common], scores[common]
    if set(a) | set(b) != set(compounds):
        raise ValueError("A drug is absent from the matched set.")

    def metric(name):
        return scores.xs(name, level=1, axis=1)

    overlap = 100 * metric("Top 100 overlap")
    if MODEL not in overlap or len(overlap.columns) != 22:
        raise ValueError("Expected scPerturbMix and 21 comparator settings.")
    summary = pd.DataFrame(index=overlap.columns)
    summary.index.name = "Method"
    summary["Family"] = [
        "scPerturbMix" if model == MODEL else
        "Pretrained encoder" if model.startswith(("scGPT", "Nicheformer", "Geneformer"))
        else "Statistical"
        for model in summary.index
    ]
    summary["Matched pairs"] = len(overlap)
    summary["Mean top-100 overlap (%)"] = overlap.mean()
    summary["Mean Pearson r"] = metric("Pearson r").mean()
    summary["Mean MSE"] = metric("MSE").mean()
    summary["Mean top-100 sign agreement (%)"] = 100 * metric("Top 100 sign agreement").mean()
    summary["Mean all-gene sign agreement (%)"] = 100 * metric("All-gene sign agreement").mean()

    # Compute paired differences before averaging or deleting any drug.
    delta = overlap.drop(columns=MODEL).rsub(overlap[MODEL], axis=0)
    leave_one_out = []
    for drug in compounds:
        include = a.ne(drug) & b.ne(drug)
        leave_one_out.append(delta.loc[include].mean())
    deleted = pd.DataFrame(leave_one_out, index=compounds)
    se = np.sqrt(n - 1) * deleted.std(axis=0, ddof=0)
    half_width = t.ppf(0.975, n - 1) * se
    summary["Overlap gain (percentage points)"] = delta.mean()
    summary["Lower 95%"] = delta.mean() - half_width
    summary["Upper 95%"] = delta.mean() + half_width
    summary["Minimum leave-one-drug-out gain"] = deleted.min()
    summary["Maximum leave-one-drug-out gain"] = deleted.max()

    print(f"{len(data):,} total pairs, {len(overlap):,} matched pairs, {n} drugs")
    print(f"{MODEL} mean top-100 overlap: {overlap[MODEL].mean():.5f}%")
    print(f"Comparator settings with lower mean overlap: {(delta.mean() > 0).sum()} of {delta.shape[1]}")
    for family in ("Statistical", "Pretrained encoder"):
        candidates = summary.index[summary["Family"] == family]
        best = overlap[candidates].mean().idxmax()
        gain = delta[best].mean()
        low, high = gain - half_width[best], gain + half_width[best]
        print(f"{best}: {overlap[best].mean():.5f}% overlap, "
              f"gain for {MODEL} {gain:.5f} percentage points "
              f"(95% CI {low:.5f} to {high:.5f})")
    return summary.sort_values("Mean top-100 overlap (%)", ascending=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, default=Path(__file__).with_name(ARCHIVE))
    parser.add_argument("--output", type=Path, help="Optional CSV file for per-method results.")
    args = parser.parse_args()
    table = compare(args.archive)
    if args.output is not None:
        if args.output.suffix.lower() != ".csv":
            parser.error("Use a .csv destination.")
        table.to_csv(args.output, float_format="%.10f")
