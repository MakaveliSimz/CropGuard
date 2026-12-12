"""TinyViT image screening with the Phase 1B crop-conditioned abstention rule.

The preprocessing, quality screen, temperature (0.933) and thresholds (conditional score >= 0.80,
selected-crop score mass >= 0.60, label restricted to the five evaluated pilot labels) are the ones
frozen in experiments/phase1b/compare.py and measured on the locked holdout. Changing any of them
invalidates the reported evaluation.
"""

import base64
import hashlib
import io
import json
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from .settings import MODEL_DIR, DATA_DIR

TEMPERATURE = json.loads((DATA_DIR / "evaluation.json").read_text(encoding="utf-8"))["temperature"]
MIN_CONDITIONAL = 0.80
MIN_CROP_MASS = 0.60
MIN_EDGE, MIN_SHARPNESS, LIGHT_RANGE = 96, 35.0, (25.0, 230.0)
EVALUATED = {
    "corn gray leaf spot": "maize_gray_leaf_spot", "corn healthy": "maize_healthy",
    "tomato early blight": "tomato_early_blight", "tomato late blight": "tomato_late_blight",
    "tomato healthy": "tomato_healthy",
}
Image.MAX_IMAGE_PIXELS = 40_000_000


class ModelUnavailable(RuntimeError):
    pass


def quality(image):
    gray = np.asarray(image.convert("L").resize((128, 128), Image.Resampling.BILINEAR), dtype=float)
    lap = gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:] - 4 * gray[1:-1, 1:-1]
    sharpness, light = float(lap.var()), float(gray.mean())
    problems = []
    if min(image.size) < MIN_EDGE:
        problems.append("too_small")
    if sharpness < MIN_SHARPNESS:
        problems.append("blurry")
    if light < LIGHT_RANGE[0]:
        problems.append("too_dark")
    if light > LIGHT_RANGE[1]:
        problems.append("too_bright")
    return problems, dict(short_edge=min(image.size), sharpness=round(sharpness, 1), brightness=round(light, 1))


def center_crop(image):
    factor = 256 / min(image.size)
    image = image.resize(tuple(round(d * factor) for d in image.size), Image.Resampling.BILINEAR)
    x, y = (image.width - 224) // 2, (image.height - 224) // 2
    return image.crop((x, y, x + 224, y + 224))


def softmax(values):
    weights = np.exp(values - values.max())
    return weights / weights.sum()


def heatmap_png(crop, cam):
    cam = np.maximum(np.asarray(cam, dtype=float).reshape(7, 7), 0)
    if cam.max() <= 0:
        return None
    cam = cam / cam.max()
    mask = Image.fromarray(np.uint8(cam * 255)).resize((224, 224), Image.Resampling.BICUBIC)
    m = np.asarray(mask, dtype=float)[..., None] / 255
    color = np.concatenate([m * 255, m * 120, np.zeros_like(m)], axis=2)
    base = np.asarray(crop, dtype=float)
    blended = np.uint8(np.clip(base * (1 - 0.45 * m) + color * 0.45 * m, 0, 255))
    buffer = io.BytesIO()
    Image.fromarray(blended).save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


class Screener:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.model_dir = model_dir
        self._session = None
        self._lock = threading.Lock()

    def available(self):
        try:
            with self._lock:
                self._load()
        except ModelUnavailable:
            return False
        return True

    def _load(self):
        if self._session is None:
            try:
                self._initialize()
            except Exception as error:
                raise ModelUnavailable("Photo checks are temporarily unavailable. Please try later.") from error
        return self._session

    def _initialize(self):
        checksums = json.loads((DATA_DIR / "model_checksums.json").read_text(encoding="utf-8"))
        for name, expected in checksums.items():
            if hashlib.sha256((self.model_dir / name).read_bytes()).hexdigest() != expected:
                raise ValueError("Model checksum mismatch")
        import onnxruntime as ort
        cfg = json.loads((self.model_dir / "config.json").read_text(encoding="utf-8"))
        self.names = cfg["classes"]
        self.crops = np.array(["maize" if c == "corn" else c for c in cfg["crops"]])
        opts = ort.SessionOptions()
        opts.intra_op_num_threads, opts.inter_op_num_threads = 2, 1
        self._session = ort.InferenceSession(str(self.model_dir / "model_xai.onnx"), sess_options=opts,
                                             providers=["CPUExecutionProvider"])


    def assess(self, payload: bytes, crop: str):
        with Image.open(io.BytesIO(payload)) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
        problems, measures = quality(image)
        result = dict(crop=crop, quality=dict(passed=not problems, problems=problems, **measures))
        if problems:
            return dict(result, decision="retake", condition=None, scores=[], heatmap_png=None, crop_match=None)
        crop_img = center_crop(image)
        tensor = np.ascontiguousarray((np.asarray(crop_img, dtype=np.float32) / 255).transpose(2, 0, 1)[None])
        with self._lock:
            session = self._load()
            logits, gradcam = session.run(["logits", "xai_gradcam"], {"image": tensor})
        logits = logits[0].astype(float)
        scaled = softmax(logits / TEMPERATURE)
        mask = np.flatnonzero(self.crops == crop)
        mass = float(scaled[mask].sum())
        order = mask[np.argsort(logits[mask])[::-1]]
        selected = int(order[0])
        conditional = float(scaled[selected] / mass) if mass > 0 else 0.0
        label = self.names[selected]
        scores = [dict(label=self.names[i], evaluated=self.names[i] in EVALUATED,
                       condition=EVALUATED.get(self.names[i]), score=round(float(scaled[i] / mass), 3))
                  for i in order[:3]]
        if mass < MIN_CROP_MASS:
            decision = "not_recognised"
        elif label not in EVALUATED:
            decision = "untested_condition"
        elif conditional < MIN_CONDITIONAL:
            decision = "uncertain"
        else:
            decision = "preliminary_match"
        return dict(result, decision=decision,
                    condition=EVALUATED.get(label) if decision == "preliminary_match" else None,
                    top_label=label, crop_match=round(mass, 3), score=round(conditional, 3), scores=scores,
                    heatmap_png=heatmap_png(crop_img, gradcam[0, selected]) if decision != "not_recognised" else None)
