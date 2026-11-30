import os
import time
import json
import numpy as np
import pandas as pd
import joblib
import serial
import serial.tools.list_ports

# Use the EXACT same feature extractor used during training
from train_model import extract_features


# ============================================================
# SETTINGS
# ============================================================

MODEL_PATH = os.path.join(
    "trained_models",
    "random_forest_model.pkl"
)

FEATURE_NAMES_PATH = os.path.join(
    "trained_models",
    "feature_names.json"
)

BAUD_RATE = 115200

# Leave None for automatic detection
SERIAL_PORT = None


# ============================================================
# FIND ESP32
# ============================================================

def find_serial_port():

    ports = list(serial.tools.list_ports.comports())

    if not ports:
        raise RuntimeError(
            "No serial device found. "
            "Connect the ESP32 and try again."
        )

    print("\nAvailable serial ports:")

    for port in ports:
        print(
            f"  {port.device} - {port.description}"
        )

    for port in ports:

        description = port.description.lower()

        if (
            "esp32" in description
            or "cp210" in description
            or "ch340" in description
            or "usb" in description
        ):
            return port.device

    if len(ports) == 1:
        return ports[0].device

    return input(
        "\nEnter ESP32 COM port: "
    ).strip()


# ============================================================
# COUNTDOWN
# ============================================================

def countdown():

    print("\nGet ready...")

    time.sleep(1)

    print("\n3")
    time.sleep(1)

    print("\n2")
    time.sleep(1)

    print("\n1")
    time.sleep(1)

    print("\n>>> PERFORM THE PHRASE NOW <<<")


# ============================================================
# RECORD ONE SAMPLE
# ============================================================

def record_from_esp32(ser):

    ser.reset_input_buffer()

    # Tell ESP32 to begin recording
    ser.write(b"START\n")

    rows = []
    recording = False

    while True:

        line = ser.readline().decode(
            "utf-8",
            errors="ignore"
        ).strip()

        if not line:
            continue

        if line == "RECORDING_START":

            recording = True
            continue

        if line == "DATA_HEADER":
            continue

        if line == "RECORDING_END":

            break

        if recording:

            parts = line.split(",")

            if len(parts) != 8:
                continue

            try:

                values = [
                    float(value)
                    for value in parts
                ]

                rows.append(values)

            except ValueError:
                continue

    if len(rows) < 100:

        raise RuntimeError(
            f"Only {len(rows)} samples received."
        )

    columns = [
        "time",
        "ax",
        "ay",
        "az",
        "gx",
        "gy",
        "gz",
        "piezo"
    ]

    df = pd.DataFrame(
        rows,
        columns=columns
    )

    return df


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 60)
    print(" SILENT SPEECH LIVE PREDICTOR")
    print("=" * 60)

    # --------------------------------------------------------
    # Load model
    # --------------------------------------------------------

    if not os.path.exists(MODEL_PATH):

        raise FileNotFoundError(
            f"Model not found:\n{MODEL_PATH}"
        )

    model = joblib.load(MODEL_PATH)

    print("\nRandom Forest model loaded.")

    print(
        f"Model expects "
        f"{model.n_features_in_} features."
    )

    # --------------------------------------------------------
    # Load feature names
    # --------------------------------------------------------

    if not os.path.exists(FEATURE_NAMES_PATH):

        raise FileNotFoundError(
            f"Feature file not found:\n"
            f"{FEATURE_NAMES_PATH}"
        )

    with open(
        FEATURE_NAMES_PATH,
        "r"
    ) as f:

        feature_names = json.load(f)

    print(
        f"Feature list contains "
        f"{len(feature_names)} features."
    )

    # --------------------------------------------------------
    # Find ESP32
    # --------------------------------------------------------

    port = SERIAL_PORT

    if port is None:
        port = find_serial_port()

    print(
        f"\nUsing serial port: {port}"
    )

    # --------------------------------------------------------
    # Connect
    # --------------------------------------------------------

    ser = serial.Serial(
        port,
        BAUD_RATE,
        timeout=1
    )

    # Give ESP32 time to reset
    time.sleep(2)

    ser.reset_input_buffer()

    print("\nESP32 connected.")

    # --------------------------------------------------------
    # Instructions
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print(" LIVE TEST")
    print("=" * 60)

    print("\nAvailable phrases:")

    print("  HELLO")
    print("  YES")
    print("  NO")
    print("  I NEED WATER")
    print("  I NEED HELP")

    print("\nKeep the sensor position the same.")

    # ========================================================
    # LIVE LOOP
    # ========================================================

    try:

        while True:

            print("\n" + "-" * 60)

            input(
                "Press ENTER when you are ready..."
            )

            # ------------------------------------------------
            # Countdown
            # ------------------------------------------------

            countdown()

            # ------------------------------------------------
            # Record
            # ------------------------------------------------

            df = record_from_esp32(ser)

            print(
                f"\nReceived {len(df)} samples."
            )

            # ------------------------------------------------
            # Feature extraction
            # ------------------------------------------------

            feature_dict = extract_features(df)

            print(
                f"Extracted "
                f"{len(feature_dict)} features."
            )

            # ------------------------------------------------
            # Convert to DataFrame
            # ------------------------------------------------

            live_features = pd.DataFrame(
                [feature_dict]
            )

            # ------------------------------------------------
            # EXACT feature order
            # ------------------------------------------------

            missing = [
                name
                for name in feature_names
                if name not in live_features.columns
            ]

            if missing:

                print(
                    "\nERROR: Missing features:"
                )

                for name in missing:
                    print(" ", name)

                break

            live_features = live_features[
                feature_names
            ]

            # ------------------------------------------------
            # Check feature count
            # ------------------------------------------------

            print(
                f"Final feature vector: "
                f"{live_features.shape[1]}"
            )

            if (
                live_features.shape[1]
                != model.n_features_in_
            ):

                print("\nERROR:")
                print(
                    f"Model expects: "
                    f"{model.n_features_in_}"
                )

                print(
                    f"Live data contains: "
                    f"{live_features.shape[1]}"
                )

                break

            # ------------------------------------------------
            # Prediction
            # ------------------------------------------------

            prediction = model.predict(
                live_features
            )[0]

            # ------------------------------------------------
            # Probability
            # ------------------------------------------------

            probabilities = model.predict_proba(
                live_features
            )[0]

            classes = model.classes_

            best_index = np.argmax(
                probabilities
            )

            confidence = (
                probabilities[best_index]
                * 100
            )

            # ------------------------------------------------
            # RESULT
            # ------------------------------------------------

            print("\n")

            print("=" * 60)

            print(
                f"  PREDICTION: {prediction}"
            )

            print(
                f"  CONFIDENCE: {confidence:.1f}%"
            )

            print("=" * 60)

            print("\nProbabilities:")

            order = np.argsort(
                probabilities
            )[::-1]

            for index in order:

                print(
                    f"  {classes[index]:20s}"
                    f" {probabilities[index] * 100:5.1f}%"
                )

    except KeyboardInterrupt:

        print(
            "\n\nStopping live predictor..."
        )

    finally:

        ser.close()

        print(
            "Serial connection closed."
        )


# ============================================================
# START
# ============================================================

if __name__ == "__main__":
    main()