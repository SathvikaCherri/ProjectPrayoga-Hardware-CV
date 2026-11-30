
import React from "react";
export default function StatusCard({ status, metrics }) {
  const labels = {
    idle: "Resting",
    calibrating: "Calibrating neutral position",
    speaking: "Mouth activity detected",
    ended: "Utterance ended",
    processing: "Processing"
  };

  const progress = metrics?.calibrationProgress ?? 0;

  return (
    <section className="panel">
      <p className="eyebrow">VISUAL ACTIVITY</p>

      <div className="status-row">
        <span className={`status-light ${status}`} />
        <h2>{labels[status] || "Waiting"}</h2>
      </div>

      {status === "calibrating" && (
        <div className="calibration">
          <div className="calibration-track">
            <div
              className="calibration-fill"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="muted small">
            Keep your face centred and your lips relaxed. Calibration: {progress}%
          </p>
        </div>
      )}

      <div className="metric-grid">
        <div>
          <span>Mouth opening</span>
          <strong>
            {metrics ? metrics.mouthOpening.toFixed(3) : "—"}
          </strong>
        </div>

        <div>
          <span>Opening change</span>
          <strong>
            {metrics ? metrics.openingChange.toFixed(3) : "—"}
          </strong>
        </div>

        <div>
          <span>Motion</span>
          <strong>
            {metrics ? metrics.motion.toFixed(4) : "—"}
          </strong>
        </div>
      </div>

      <p className="muted small">
        Mouth activity is estimated from calibrated lip opening and movement.
        It is not a word or phoneme prediction.
      </p>

      {metrics?.baseline !== null && metrics?.baseline !== undefined && (
        <p className="muted small">
          Neutral mouth baseline: {metrics.baseline.toFixed(3)}
        </p>
      )}
    </section>
  );
}
