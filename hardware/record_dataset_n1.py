import csv
import time
from pathlib import Path

import serial
from serial.tools import list_ports

# Save recordings beside this Python file.
BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "silent_speech_dataset"

BAUD_RATE = 115200
COUNTDOWN_SECONDS = 5
RECORDING_SECONDS = 5

PHRASES = [
    "HELLO",
    "YES",
    "NO",
    "I_NEED_WATER",
    "I_NEED_HELP",
    "I_AM_IN_PAIN",
    "CALL_THE_DOCTOR",
]

CSV_COLUMNS = ["phrase", "time", "ax", "ay", "az", "gx", "gy", "gz", "piezo"]


def choose_phrase():
    print("\nChoose the phrase to record:")
    for i, phrase in enumerate(PHRASES, start=1):
        print(f"{i}. {phrase}")

    while True:
        choice = input(f"Enter a number (1-{len(PHRASES)}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(PHRASES):
            return PHRASES[int(choice) - 1]
        print("Invalid choice. Try again.")


def choose_port():
    ports = list(list_ports.comports())
    if ports:
        print("\nAvailable serial ports:")
        for i, port in enumerate(ports, start=1):
            print(f"{i}. {port.device} - {port.description}")

        port_names = [p.device for p in ports]
        default = port_names[0]
        choice = input(f"Enter port name (press Enter for {default}): ").strip()
        if not choice:
            return default
        return choice

    return input("No ports detected. Enter your ESP32 port (e.g. COM3): ").strip()


def next_csv_path(phrase):
    phrase_dir = DATASET_DIR / phrase
    phrase_dir.mkdir(parents=True, exist_ok=True)

    existing_numbers = []
    for path in phrase_dir.glob("*.csv"):
        # Recognizes recording_001.csv, recording_002.csv, etc.
        digits = "".join(ch for ch in path.stem if ch.isdigit())
        if digits:
            existing_numbers.append(int(digits))

    next_number = max(existing_numbers, default=0) + 1
    return phrase_dir / f"recording_{next_number:03d}.csv"


def parse_sensor_line(line):
    # Supports comma-separated sensor rows with 7 values:
    # ax,ay,az,gx,gy,gz,piezo
    # Also accepts an optional leading timestamp (8 values).
    parts = [part.strip() for part in line.split(",")]
    if len(parts) == 8:
        try:
            timestamp = float(parts[0])
            values = [float(x) for x in parts[1:]]
            return timestamp, values
        except ValueError:
            pass

    if len(parts) == 7:
        try:
            values = [float(x) for x in parts]
            return time.time(), values
        except ValueError:
            return None

    return None


def countdown(seconds):
    print("\nGet ready. Recording starts in:")
    for remaining in range(seconds, 0, -1):
        print(f"  {remaining}...", flush=True)
        time.sleep(1)
    print("RECORDING NOW! Speak/mouth the selected phrase.", flush=True)


def main():
    print("=== ProjectPrayoga Dataset Recorder ===")
    phrase = choose_phrase()
    port = choose_port()
    if not port:
        print("No serial port provided. Exiting.")
        return

    output_path = next_csv_path(phrase)
    print(f"\nSelected phrase: {phrase}")
    print(f"Output file: {output_path}")
    input("Connect/prepare the sensor, then press Enter when ready...")

    try:
        with serial.Serial(port, BAUD_RATE, timeout=1) as ser:
            # ESP32 boards often reset when the serial port opens.
            time.sleep(2)
            ser.reset_input_buffer()

            countdown(COUNTDOWN_SECONDS)
            start_time = time.time()
            rows = []

            while time.time() - start_time < RECORDING_SECONDS:
                raw = ser.readline().decode("utf-8", errors="ignore").strip()
                if not raw:
                    continue

                # Ignore textual status messages from the ESP32.
                parsed = parse_sensor_line(raw)
                if parsed is None:
                    continue

                sample_time, values = parsed
                rows.append([phrase, sample_time, *values])

            if not rows:
                print(
                    "\nNo valid sensor rows were received. "
                    "Check the ESP32 serial output is comma-separated "
                    "ax,ay,az,gx,gy,gz,piezo at 115200 baud."
                )
                return

            with output_path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(CSV_COLUMNS)
                writer.writerows(rows)

            print(f"\nSaved {len(rows)} sensor rows to:")
            print(output_path)
            print("Run the script again to record another phrase.")

    except serial.SerialException as exc:
        print(f"\nCould not open serial port {port}: {exc}")
        print("Close Arduino Serial Monitor/Plotter and try again.")
    except KeyboardInterrupt:
        print("\nRecording stopped by user. No partial file was saved.")


if __name__ == "__main__":
    main()
