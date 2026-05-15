# Open Router BGE-small V2 Plan And Results

## Goal

Improve open-world routing, especially `accuracy_unseen`, under the protocol:

1. Inference input is `query + candidate class list`.
2. Training does not include all inference candidate classes.
3. Unseen classes can still appear at inference time with class profiles.

## What V2 Changes

Compared with the first `bge-small bi-encoder` run, V2 adds:

1. Richer class profiles
   - Dataset registry summary
   - Group/domain/modality metadata
   - Query-routing boundary description
   - Positive and negative routing cue terms
   - A small profile support set per class

2. Cleaner open-world data split
   - Each class reserves `profile_examples_per_class=8` support examples.
   - Support examples are used only to describe the candidate class.
   - Evaluation rows exclude those support examples.
   - Unseen classes are still excluded from model training.

3. Hard-negative triplet training
   - Training examples are `(query, positive_profile, hard_negative_profile)`.
   - Negatives are chosen by TF-IDF nearest profile similarity.

4. Stronger evaluation
   - Reports `accuracy`, `accuracy_seen`, `accuracy_unseen`, `gap_unseen`.
   - Adds `hit_at_3`.
   - Adds random baseline under the same candidate lists.

## Scripts

1. Data preparation:

```bash
/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/open_router/prepare_biencoder_data_v2.py \
  --selected-root outputs/query_context_independent_filtering_formal_complete_current \
  --datasets-yaml configs/datasets.yaml \
  --output-dir data/processed/open_router_bge_small_v2 \
  --seed 42 \
  --min-samples-per-class 30 \
  --profile-examples-per-class 8 \
  --negatives-per-query 8 \
  --candidate-size 8
```

2. Training:

```bash
/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/open_router/train_bge_biencoder_v2.py \
  --data-dir data/processed/open_router_bge_small_v2 \
  --model-name BAAI/bge-small-en-v1.5 \
  --output-dir outputs/open_router/bge_small_biencoder_v2 \
  --loss triplet \
  --epochs 3 \
  --batch-size 24 \
  --lr 2e-5 \
  --max-length 256 \
  --max-negatives-per-query 4 \
  --warmup-ratio 0.1
```

3. Evaluation:

```bash
/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/open_router/eval_biencoder_router_v2.py \
  --data-dir data/processed/open_router_bge_small_v2 \
  --model-dir outputs/open_router/bge_small_biencoder_v2 \
  --output outputs/open_router/bge_small_biencoder_v2_eval/summary.json \
  --batch-size 32 \
  --seed 42
```

4. One-shot run:

```bash
sh experiments/open_router_bge_small/run_v2.sh
```

## Ablation And Split Scripts

### Profile ablation

Run four profile variants:

1. `full`
2. `no_support`
3. `no_cues`
4. `metadata_only`

Command:

```bash
sh experiments/open_router_bge_small/run_v2_ablation.sh
```

Each run writes isolated outputs:

```text
data/processed/open_router_bge_small_v2_ablation_<profile_mode>
outputs/open_router/bge_small_biencoder_v2_ablation_<profile_mode>
outputs/open_router/bge_small_biencoder_v2_ablation_<profile_mode>_eval
```

### Alternative split 1

Purpose: hold out finance/legal/housing-style classes as unseen.

Command:

```bash
sh experiments/open_router_bge_small/run_v2_split_alt1.sh
```

Prepared data size:

1. `train_pairs=5444`
2. `eval_seen=1658`
3. `eval_unseen=1229`
4. `support_rows=128`

### Alternative split 2

Purpose: hold out open/housing/financial document style classes as unseen.

Command:

```bash
sh experiments/open_router_bge_small/run_v2_split_alt2.sh
```

Prepared data size:

1. `train_pairs=4203`
2. `eval_seen=1991`
3. `eval_unseen=2355`
4. `support_rows=128`

### Result aggregation

After running any V2 experiments:

```bash
/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/open_router/summarize_v2_runs.py \
  --root outputs/open_router \
  --pattern 'bge_small_biencoder_v2*_eval/summary.json' \
  --output outputs/open_router/open_router_v2_summary_table.json
```

## Data Prepared

The V2 data preparation has been run once successfully:

1. `class_count=16`
2. `train_pairs=4066`
3. `eval_seen=2609`
4. `eval_unseen=1897`
5. `support_rows=128`

Output directory:

```text
data/processed/open_router_bge_small_v2
```

## Expected Reading

Use the original BGE-small bi-encoder result as the current reference:

1. `overall accuracy=0.345243`
2. `seen accuracy=0.532852`
3. `unseen accuracy=0.089165`
4. `gap_unseen=0.443687`

V2 should be considered helpful if it improves one of:

1. `accuracy_unseen`
2. `hit_at_3_unseen`
3. lower `gap_unseen`

It should not be judged only by overall accuracy, because the main research target is open-world generalization.

## Completed Results

Result table:

```text
run                         acc      seen     unseen   gap      hit@3   unseen_hit@3
v2 full                     0.3233   0.2066   0.4839  -0.2773  0.5810  0.6742
no_support                  0.2379   0.2223   0.2594  -0.0370  0.5708  0.6647
no_cues                     0.2326   0.2572   0.1987   0.0585  0.6294  0.7733
metadata_only               0.2246   0.2537   0.1845   0.0692  0.5863  0.6885
split_alt1                  0.3055   0.4270   0.1416   0.2854  0.7561  0.9300
split_alt2                  0.2073   0.2330   0.1856   0.0475  0.3659  0.2344
random                      0.1245   ~0.125  ~0.124  ~0.001  0.3691  ~0.364
```

## Interpretation

1. Full profile is the strongest single setting on the main split.
2. Support examples are critical for top-1 unseen routing.
3. Routing cues help convert high-ranking candidates into top-1 predictions.
4. Cross-split performance varies substantially, so unseen generalization should be reported by split and by class.
5. The strongest stable claim is not that the model solves all unseen routing, but that rich candidate profiles make open-world routing learnable with a small bi-encoder.
