from argparse import Namespace
import os
import sys
import torch

# Add the vendored Auto-AVSR repository to Python's import path.
VENDOR_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "vendor", "auto_avsr")
)

sys.path.insert(0, VENDOR_PATH)

from lightning import ModelModule


def main():
    checkpoint_path = "/models/auto_avsr_vsr.pth"

    print("=" * 60)
    print("PROJECT PRAYOGACV - AUTO-AVSR MODEL TEST")
    print("=" * 60)

    print("\n1. Checking checkpoint...")
    assert os.path.exists(checkpoint_path), "Checkpoint not found!"

    print("Checkpoint found:", checkpoint_path)

    print("\n2. Loading checkpoint...")
    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True
    )

    print("Checkpoint keys:", len(checkpoint))

    print("\n3. Initializing video recognition architecture...")

    args = Namespace(
    modality="video",
    ctc_weight=0.1,
    pretrained_model_path=None,
    transfer_frontend=False,
    transfer_encoder=False,
)

    model_module = ModelModule(args)

    print("\n4. Loading pretrained weights...")

    model_module.model.load_state_dict(checkpoint)

    model_module.eval()

    print("\n5. Model successfully initialized!")

    print("Architecture:", type(model_module.model).__name__)
    print("Parameters:",
          sum(p.numel() for p in model_module.model.parameters()))

    print("Device: CPU")
    print("Model ready for inference testing.")

    print("\n" + "=" * 60)
    print("AUTO-AVSR MODEL LOADING TEST PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
