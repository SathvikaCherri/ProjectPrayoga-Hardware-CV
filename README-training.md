# Training scaffold

The starter includes a small temporal CNN + BiLSTM baseline in `app/visual_model.py`.
It is provided to establish an original training-code path. It is not pretrained and
will not produce useful lip-reading predictions without a suitable dataset and training.

## Manifest format

Create a JSON Lines file. Each line describes one utterance:

```json
{"video": "processed/clip_0001.pt", "tokens": [8, 5, 12, 12, 15], "language": "en"}
```

Each `.pt` video tensor must have shape `(time, 1, height, width)` and values normalised
to `[0, 1]`. Tokens are integer IDs from a vocabulary you define. Reserve token ID 0
for CTC blank. Keep the vocabulary and mapping with the checkpoint.

Run training in an environment with PyTorch installed:

```bash
python -m app.train --manifest /data/train.jsonl --output /models/model.pt --epochs 10
```

The Docker image intentionally does not download datasets or pretrained weights.
Use Google Colab for GPU training, follow the dataset's licence/terms, and export the
compatible checkpoint and vocabulary yourself.

For a serious multilingual system, use a strong pretrained VSR encoder and evaluate
each language separately. This baseline is only an educational starting point.
