import sys
from pathlib import Path

import cv2
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

MODEL_NAME = "openai/clip-vit-base-patch32"

CATEGORIES = [
    "a video showing cooking and preparing food",
    "a video showing a person dancing",
    "a video showing a sports match",
    "an educational video showing a lesson or explanation",
    "a children's animated cartoon",
    "a travel video showing tourist destinations",
]

CATEGORY_NAMES = [
    "Cooking",
    "Dancing",
    "Sports",
    "Education",
    "Kids Cartoon",
    "Traveling",
]


def classify_video(video_path):
    video_path = Path(video_path)

    if not video_path.is_file():
        print(f"Error: Video not found: {video_path}")
        return

    print("Loading pretrained CLIP model...")

    processor = CLIPProcessor.from_pretrained(MODEL_NAME)
    model = CLIPModel.from_pretrained(MODEL_NAME)
    model.eval()

    video = cv2.VideoCapture(str(video_path))

    if not video.isOpened():
        print("Error: Could not open this video.")
        return

    total_frames = int(video.get(cv2.CAP_PROP_FRAME_COUNT))

    if total_frames <= 0:
        video.release()
        print("Error: No readable frames found.")
        return

    # Sample up to 8 frames spread throughout the video.
    frame_positions = [
        int(i * (total_frames - 1) / 7) for i in range(8)
    ]

    frames = []

    for position in frame_positions:
        video.set(cv2.CAP_PROP_POS_FRAMES, position)
        success, frame = video.read()

        if success:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frames.append(Image.fromarray(frame))

    video.release()

    if not frames:
        print("Error: Could not extract video frames.")
        return

    print(f"Analyzing {len(frames)} frames...")

    inputs = processor(
        text=CATEGORIES,
        images=frames,
        return_tensors="pt",
        padding=True,
    )

    with torch.no_grad():
        outputs = model(**inputs)
        similarities = outputs.logits_per_image.softmax(dim=1)

    # Average category scores across the sampled frames.
    average_scores = similarities.mean(dim=0)

    best_index = int(average_scores.argmax())
    confidence = float(average_scores[best_index]) * 100

    print("\n===== GenreAI Prediction =====")
    print(f"Video: {video_path.name}")
    print(f"Predicted category: {CATEGORY_NAMES[best_index]}")
    print(f"Relative score: {confidence:.2f}%")
    print("\nCategory scores:")

    for index in average_scores.argsort(descending=True).tolist():
        print(
            f"{CATEGORY_NAMES[index]}: "
            f"{float(average_scores[index]) * 100:.2f}%"
        )

    print("\nNote: Scores are relative CLIP similarities,")
    print("not calibrated probabilities of correctness.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(
            'Usage: python .\\scripts\\classify_video.py '
            '"C:\\path\\to\\your\\video.mp4"'
        )
        sys.exit(1)

    classify_video(sys.argv[1])