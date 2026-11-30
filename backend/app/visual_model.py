"""Small temporal CNN baseline for experimentation with mouth-frame sequences.

Input shape: (batch, time, channels, height, width)
This is a research scaffold, not a production lip-reading architecture.
"""
import torch
from torch import nn

class VisualSpeechBaseline(nn.Module):
    def __init__(self, vocab_size=40, feature_size=256):
        super().__init__()
        self.spatial = nn.Sequential(
            nn.Conv2d(1, 32, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 128, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((1, 1))
        )
        self.temporal = nn.LSTM(
            input_size=128,
            hidden_size=feature_size // 2,
            num_layers=2,
            batch_first=True,
            bidirectional=True,
            dropout=0.2
        )
        self.classifier = nn.Linear(feature_size, vocab_size)

    def forward(self, video):
        batch, time, channels, height, width = video.shape
        images = video.reshape(batch * time, channels, height, width)
        features = self.spatial(images).flatten(1)
        features = features.reshape(batch, time, -1)
        sequence, _ = self.temporal(features)
        logits = self.classifier(sequence)
        return logits.log_softmax(dim=-1)
