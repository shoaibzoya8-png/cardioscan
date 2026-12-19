"""Global model state. The model + fitted feature pipeline are loaded ONCE at FastAPI startup
(lifespan event in main.py) and reused by every request - never loaded per request."""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from pipeline import model as model_mod
from pipeline.constants import CLASS_NAMES, N_SAMPLES

log = logging.getLogger("app.ml_state")


@dataclass
class MLState:
    model: object | None = None
    features: object | None = None
    meta: dict = field(default_factory=dict)
    importance: list[float] = field(default_factory=list)
    samples: dict = field(default_factory=dict)            # name -> {"label": int, "values": np.ndarray}
    lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def ready(self) -> bool:
        return self.model is not None and self.features is not None

    def load(self, artifacts_dir: Path) -> bool:
        """(Re)load artifacts from disk. Returns False (and stays 'not ready') if not trained yet."""
        try:
            mdl, feats, meta = model_mod.load_artifacts(artifacts_dir)
        except FileNotFoundError as e:
            log.warning("Model not loaded: %s", e)
            return False
        samples = self._load_samples(Path(artifacts_dir) / model_mod.SAMPLES_FILE)
        with self.lock:
            self.model, self.features, self.meta = mdl, feats, meta
            self.importance = model_mod.band_importance(mdl)
            self.samples = samples
        log.info("Loaded model %s (%d sample beats)", meta.get("model_version"), len(samples))
        return True

    @staticmethod
    def _load_samples(path: Path) -> dict:
        if not path.exists():
            return {}
        arr = np.loadtxt(path, delimiter=",", ndmin=2)
        out = {}
        for i, row in enumerate(arr):
            label = int(row[N_SAMPLES])
            name = f"sample_{i:03d}_{CLASS_NAMES[label]}_label{label}.csv"
            out[name] = {"label": label, "values": row[:N_SAMPLES].astype(np.float32)}
        return out


state = MLState()
