"""Minimal CTC training loop for the ProjectPrayogaCV visual baseline."""
import argparse
from pathlib import Path
import torch
from torch.utils.data import DataLoader
from .dataset import MouthSequenceDataset, collate_sequences
from .visual_model import VisualSpeechBaseline

def train_one_epoch(model, loader, optimizer, criterion, device):
    model.train()
    running_loss = 0.0
    for videos, targets, input_lengths, target_lengths in loader:
        videos = videos.to(device)
        targets = targets.to(device)
        optimizer.zero_grad(set_to_none=True)
        log_probs = model(videos).transpose(0, 1)
        loss = criterion(
            log_probs,
            targets,
            input_lengths.to(device),
            target_lengths.to(device)
        )
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
        optimizer.step()
        running_loss += float(loss.detach().cpu())
    return running_loss / max(len(loader), 1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", default="model.pt")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--vocab-size", type=int, default=40)
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dataset = MouthSequenceDataset(args.manifest)
    loader = DataLoader(
        dataset,
        batch_size=args.batch_size,
        shuffle=True,
        collate_fn=collate_sequences
    )
    model = VisualSpeechBaseline(vocab_size=args.vocab_size).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
    criterion = torch.nn.CTCLoss(blank=0, zero_infinity=True)

    for epoch in range(args.epochs):
        loss = train_one_epoch(model, loader, optimizer, criterion, device)
        print(f"epoch={epoch + 1}/{args.epochs} loss={loss:.4f} device={device}")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "model_state_dict": model.state_dict(),
        "vocab_size": args.vocab_size,
        "architecture": "VisualSpeechBaseline",
        "device_used_for_training": device
    }, output)
    print(f"Saved checkpoint: {output.resolve()}")

if __name__ == "__main__":
    main()
