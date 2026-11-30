"""Manifest-backed dataset for preprocessed mouth video tensors."""
import json
from pathlib import Path
import torch
from torch.utils.data import Dataset

class MouthSequenceDataset(Dataset):
    def __init__(self, manifest_path):
        self.root = Path(manifest_path).parent
        self.records = []
        with open(manifest_path, "r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    self.records.append(json.loads(line))

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        record = self.records[index]
        video_path = self.root / record["video"]
        video = torch.load(video_path, map_location="cpu", weights_only=True).float()
        tokens = torch.tensor(record["tokens"], dtype=torch.long)
        if video.ndim != 4:
            raise ValueError(f"Expected T,C,H,W tensor, got {tuple(video.shape)}")
        return video, tokens

def collate_sequences(batch):
    videos, targets = zip(*batch)
    lengths = torch.tensor([item.shape[0] for item in videos], dtype=torch.long)
    target_lengths = torch.tensor([item.numel() for item in targets], dtype=torch.long)
    max_time = int(lengths.max())
    padded = videos[0].new_zeros((len(videos), max_time, *videos[0].shape[1:]))
    for row, video in enumerate(videos):
        padded[row, :video.shape[0]] = video
    joined_targets = torch.cat(targets)
    return padded, joined_targets, lengths, target_lengths
