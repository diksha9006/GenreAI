import torch
from transformers import CLIPModel, CLIPProcessor

MODEL_NAME = "openai/clip-vit-base-patch32"

print("Loading pretrained CLIP model...")
print("The first download may take a few minutes.")

processor = CLIPProcessor.from_pretrained(MODEL_NAME)
model = CLIPModel.from_pretrained(MODEL_NAME)

model.eval()

categories = [
    "a video frame showing cooking and preparing food",
    "a video frame showing a person dancing",
    "a video frame showing a sports match",
    "a video frame showing a teacher explaining a subject",
    "a video frame showing a children's cartoon",
    "a video frame showing travel and tourist destinations",
]

print("\nGenreAI categories:")
for category in categories:
    print("-", category)

print("\nModel loaded successfully!")
print("Device:", "GPU" if torch.cuda.is_available() else "CPU")
print("GenreAI is ready for the next test.")