"""
Zero-shot video classification for GenreAI using pretrained CLIP
(openai/clip-vit-base-patch32). No custom training required.

Scores are relative CLIP similarity scores (softmax over categories, averaged
across sampled frames). They are NOT calibrated probabilities.
"""
from __future__ import annotations

import logging
import os
import threading
from typing import Any

logger = logging.getLogger("genreai.video_clip")

MODEL_ID = os.getenv("GENREAI_CLIP_MODEL", "openai/clip-vit-base-patch32")
DEFAULT_NUM_FRAMES = int(os.getenv("GENREAI_VIDEO_FRAMES", "8"))
MAX_SCAN_FRAMES = 20000
SUPPORTED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v", ".mpeg", ".mpg", ".wmv"}
PROMPT_TEMPLATE = "a frame from a video of {}"

# To add a category, add a key with 1-3 short visual descriptions.
VIDEO_CATEGORIES: dict[str, list[str]] = {
    "Cooking and Food": ["someone cooking food in a kitchen", "a plate of freshly prepared food"],
    "Dancing": ["people dancing", "a dancer performing choreography"],
    "Sports": ["athletes playing a sport", "a sports match on a field or court"],
    "Education and Learning": ["a teacher explaining a lesson at a whiteboard", "a lecture slide from an online tutorial"],
    "Animation and Cartoons": ["a scene from an animated cartoon", "colorful animated characters"],
    "Travel and Tourism": ["tourists visiting a famous landmark", "a scenic travel destination"],
    "Gaming": ["gameplay footage from a video game", "a person playing video games with a controller"],
    "Technology and Programming": ["a programmer writing code on a computer", "computer code in a text editor"],
    "Fitness and Exercise": ["a person working out in a gym", "someone doing exercise or yoga"],
    "News and Current Affairs": ["a news anchor in a TV news studio", "a television news broadcast with headlines"],
    "Comedy and Entertainment": ["a stand-up comedian performing on stage", "a funny comedy sketch"],
    "Movies and Cinema": ["a cinematic scene from a movie", "a film still with dramatic lighting"],
    "Music Performances": ["a band performing live music on stage", "a musician playing an instrument"],
    "Nature and Wildlife": ["wild animals in their natural habitat", "a landscape of forests, mountains or ocean"],
    "Animals and Pets": ["a pet dog or cat at home", "a cute pet playing"],
    "Fashion and Lifestyle": ["a model on a fashion runway", "a person showing stylish clothing outfits"],
    "Beauty and Makeup": ["a person applying makeup", "a close-up of a makeup or skincare tutorial"],
    "Science and Experiments": ["a scientist doing an experiment in a laboratory", "a science demonstration with test tubes"],
    "DIY and Crafts": ["hands making a handmade craft project", "a person building something with tools at a workbench"],
    "Home and Gardening": ["a person gardening with plants and soil", "a home interior being decorated or renovated"],
    "Vehicles and Automobiles": ["a car driving on a road", "a close-up of a car, motorcycle or truck"],
    "Business and Finance": ["stock market charts and financial graphs", "business people in a meeting in an office"],
    "Interviews and Podcasts": ["two people talking into microphones in a podcast studio", "a seated interview between two people"],
    "Vlogs and Daily Life": ["a person talking to the camera in a selfie-style vlog", "everyday life filmed with a handheld camera"],
    "History and Documentaries": ["archival black and white historical footage", "a documentary about historical events"],
    "Art and Drawing": ["an artist painting on a canvas", "a hand drawing a sketch on paper"],
    "Weddings and Events": ["a wedding ceremony with a bride and groom", "guests celebrating at a party or event"],
    "Product Reviews": ["a person holding up and reviewing a product", "an unboxing of a new product"],
}


# ---------- Errors (map these to HTTP responses in your route) ----------
class VideoClassifierError(Exception):
    http_status = 500
    code = "video_classification_error"

class DependencyMissingError(VideoClassifierError):
    http_status = 503
    code = "dependency_missing"

class ModelNotReadyError(VideoClassifierError):
    http_status = 503
    code = "model_not_ready"

class InvalidVideoError(VideoClassifierError):
    http_status = 400
    code = "invalid_video"

class InferenceError(VideoClassifierError):
    http_status = 500
    code = "inference_failed"


# ---------- Frame extraction ----------
def extract_frames(path: str, num_frames: int = DEFAULT_NUM_FRAMES):
    try:
        import cv2
        from PIL import Image
    except ImportError as e:
        raise DependencyMissingError(f"Missing dependency '{e.name}'. Install opencv-python and pillow.") from e

    ext = os.path.splitext(path)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise InvalidVideoError(f"Unsupported format '{ext or 'unknown'}'. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        raise InvalidVideoError("The uploaded video file is empty or missing.")

    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise InvalidVideoError("The video could not be opened. It may be corrupted or use an unsupported codec.")

    frames = []
    try:
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
        if total > 0:
            start, end = int(total * 0.05), max(int(total * 0.05) + 1, int(total * 0.95))
            n = max(1, min(num_frames, end - start))
            for i in range(n):
                cap.set(cv2.CAP_PROP_POS_FRAMES, start + int((end - start) * (i + 0.5) / n))
                ok, frame = cap.read()
                if ok and frame is not None:
                    frames.append(frame)

        if not frames:
            # Fallback for containers that don't report a frame count or don't support seeking.
            cap.release()
            cap = cv2.VideoCapture(path)
            buf, stride, i = [], 1, 0
            while i < MAX_SCAN_FRAMES:
                ok, frame = cap.read()
                if not ok:
                    break
                if i % stride == 0:
                    buf.append(frame)
                    if len(buf) >= 2 * num_frames:
                        buf, stride = buf[::2], stride * 2
                i += 1
            if buf:
                step = max(1, len(buf) // num_frames)
                frames = buf[::step][:num_frames]
            total = total or i
    finally:
        cap.release()

    if not frames:
        raise InvalidVideoError("No readable frames could be extracted from this video.")

    images = [Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)) for f in frames]
    meta = {
        "frame_count": total,
        "fps": round(fps, 2) if fps else None,
        "duration_seconds": round(total / fps, 2) if fps and total else None,
    }
    return images, meta


# ---------- Classifier ----------
class ClipVideoClassifier:
    def __init__(self, model_id: str = MODEL_ID, categories: dict[str, list[str]] | None = None):
        self.model_id = model_id
        self.categories = dict(categories or VIDEO_CATEGORIES)
        self._lock = threading.Lock()
        self._state = "not_loaded"  # not_loaded | loading | ready | error
        self._error: str | None = None
        self._torch = self._model = self._processor = self._text_emb = None
        self._labels: list[str] = []

    def status(self) -> dict[str, Any]:
        return {
            "ready": self._state == "ready",
            "state": self._state,
            "model": self.model_id,
            "backend": "clip-zero-shot",
            "device": "cpu",
            "num_categories": len(self.categories),
            "error": self._error,
        }

    def load(self) -> None:
        if self._state == "ready":
            return
        with self._lock:
            if self._state == "ready":
                return
            self._state, self._error = "loading", None
            try:
                import torch
                from transformers import CLIPModel, CLIPProcessor
            except ImportError as e:
                self._state, self._error = "error", f"Missing dependency '{e.name}'. Install torch and transformers."
                raise DependencyMissingError(self._error) from e
            try:
                model = CLIPModel.from_pretrained(self.model_id)
                processor = CLIPProcessor.from_pretrained(self.model_id)
                model.eval().to("cpu")
                self._torch, self._model, self._processor = torch, model, processor
                self._build_text_embeddings()
                self._state = "ready"
                logger.info("CLIP video classifier ready (%s)", self.model_id)
            except Exception as e:
                self._state = "error"
                self._error = f"Could not load CLIP model '{self.model_id}': {e}"
                logger.exception("CLIP load failed")
                raise ModelNotReadyError(self._error) from e

    def _build_text_embeddings(self) -> None:
        torch = self._torch
        labels = list(self.categories)
        prompts, owners = [], []
        for idx, label in enumerate(labels):
            for desc in self.categories[label]:
                prompts.append(PROMPT_TEMPLATE.format(desc))
                owners.append(idx)
        with torch.no_grad():
            tok = self._processor.tokenizer(prompts, padding=True, truncation=True, return_tensors="pt")
            out = self._model.text_model(input_ids=tok["input_ids"], attention_mask=tok["attention_mask"])
            emb = self._model.text_projection(out.pooler_output)
            emb = emb / emb.norm(dim=-1, keepdim=True)
            owners_t = torch.tensor(owners)
            cat = torch.stack([emb[owners_t == i].mean(0) for i in range(len(labels))])
            self._text_emb = cat / cat.norm(dim=-1, keepdim=True)
        self._labels = labels

    def classify(self, path: str, top_k: int = 5, num_frames: int = DEFAULT_NUM_FRAMES) -> dict[str, Any]:
        self.load()
        images, meta = extract_frames(path, num_frames)
        torch = self._torch
        try:
            with torch.no_grad():
                pixel_values = self._processor(images=images, return_tensors="pt")["pixel_values"]
                vout = self._model.vision_model(pixel_values=pixel_values)
                img = self._model.visual_projection(vout.pooler_output)
                img = img / img.norm(dim=-1, keepdim=True)
                cos = img @ self._text_emb.T                      # [frames, categories]
                per_frame = (cos * self._model.logit_scale.exp()).softmax(dim=-1)
                agg, mean_cos = per_frame.mean(0), cos.mean(0)
                votes = per_frame.argmax(dim=-1)
        except Exception as e:
            logger.exception("CLIP inference failed")
            raise InferenceError(f"Video classification failed during inference: {e}") from e

        order = agg.argsort(descending=True).tolist()[:max(1, top_k)]
        ranked = [{
            "category": self._labels[i],
            "score": round(float(agg[i]), 4),
            "cosine_similarity": round(float(mean_cos[i]), 4),
            "frame_votes": int((votes == i).sum()),
        } for i in order]

        return {
            "predicted_category": ranked[0]["category"],
            "score": ranked[0]["score"],
            "alternatives": ranked[1:],
            "top_predictions": ranked,
            "score_type": "similarity",
            "score_note": "Relative CLIP similarity scores averaged across frames. Not calibrated probabilities.",
            "frames_analyzed": len(images),
            "video": meta,
            "model": self.model_id,
        }


_instance: ClipVideoClassifier | None = None
_instance_lock = threading.Lock()

def get_classifier() -> ClipVideoClassifier:
    global _instance
    if _instance is None:
        with _instance_lock:
            if _instance is None:
                _instance = ClipVideoClassifier()
    return _instance

def warmup_in_background() -> None:
    """Call once at server startup so the first request doesn't wait for the download."""
    def _run():
        try:
            get_classifier().load()
        except VideoClassifierError:
            pass  # error is recorded and reported by status()
    threading.Thread(target=_run, daemon=True, name="clip-warmup").start()