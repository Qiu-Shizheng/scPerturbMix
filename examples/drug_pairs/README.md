# Comparing the effects of two drugs

The [OP3 screen](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE279945) measured gene expression in human immune cells. Responses in B, T and natural killer cells provided the training observations. Myeloid cells from the same donors provided the test observations.

## Run the analysis

From the repository root, use Python with NumPy, pandas and SciPy.

```bash
python -m pip install numpy pandas scipy
python examples/drug_pairs/matched_drug_pairs.py --output matched_drug_pairs.csv
```

The ZIP contains one CSV of aggregate scores for each unordered pair of separately administered drugs. The script summarises these existing predictions and computes paired differences and intervals. It runs on a CPU without a model download or training step.

## Read the results

For each drug pair, the overlap score is the fraction of the 100 largest absolute expression differences in the observations that also appear in the predicted top 100. A higher overlap indicates better recovery of genes that distinguish the treatments.

There are 8,001 pairs of 127 drugs. Two pooled Stein estimators gave identical effects for six pairs, leaving 7,995 pairs with scores for every method. Each of these pairs receives equal weight.

| Method | Mean overlap | Difference from scPerturbMix in percentage points, calculated as scPerturbMix minus comparator |
| --- | ---: | ---: |
| scPerturbMix | 20.80% | — |
| Gene shrinkage | 19.26% | 1.53 |
| Frozen Geneformer V2 | 16.28% | 4.52 |

The output CSV includes all 21 comparator settings. Differences use unrounded values. Each jackknife replicate omits one drug and all its pairs. The pointwise 95% intervals keep the fitted predictions and comparator identities fixed.
