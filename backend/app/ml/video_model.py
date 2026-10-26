"""Frame-based video classifier: frozen ImageNet MobileNetV2 backbone + a small trained head.

IMPORTANT: The backbone's ImageNet weights are generic image features. They are NOT a genre
classifier. All genre knowledge comes from the head trained on YOUR labelled video dataset.
"""
from __future__ import annotations

from pathlib import Path

from app.ml.video_features import FRAME_SIZE

BACKBONE_NAME = "mobilenet_v2"
EMBEDDING_DIM = 1280
BACKBONE_WEIGHTS_FILE = "video_backbone_mobilenetv2.weights.h5"


def build_backbone(weights_file: Path | None = None, download_imagenet: bool = False):
    """Return MobileNetV2 (no classifier) producing a 1280-d embedding per frame.

    - download_imagenet=True: fetches ImageNet weights from the Keras servers (needs internet).
    - weights_file: loads weights previously saved by train_video_model.py (no internet needed).
    """
    import tensorflow as tf

    backbone = tf.keras.applications.MobileNetV2(
        input_shape=(FRAME_SIZE, FRAME_SIZE, 3),
        include_top=False,
        pooling="avg",
        weights="imagenet" if download_imagenet else None,
    )
    if weights_file is not None:
        backbone.load_weights(str(weights_file))
    backbone.trainable = False
    return backbone


def build_head(n_classes: int):
    import tensorflow as tf
    from tensorflow.keras import layers, models

    inputs = layers.Input(shape=(EMBEDDING_DIM,))
    x = layers.Dense(256, activation="relu")(inputs)
    x = layers.Dropout(0.5)(x)
    outputs = layers.Dense(n_classes, activation="softmax")(x)
    head = models.Model(inputs, outputs, name="genreai_video_head")
    head.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return head
