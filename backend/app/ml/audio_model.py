"""Keras CNN used for music genre classification (TensorFlow is imported lazily)."""
from __future__ import annotations

from app.ml.audio_features import INPUT_SHAPE


def build_music_cnn(n_classes: int, input_shape=INPUT_SHAPE, base_filters: int = 32):
    """A compact 4-block CNN over log-mel spectrograms.

    Loss: sparse categorical cross-entropy (integer labels). Optimizer: Adam.
    """
    import tensorflow as tf
    from tensorflow.keras import layers, models

    inputs = layers.Input(shape=input_shape)
    x = inputs
    for mult in (1, 2, 4, 4):
        x = layers.Conv2D(base_filters * mult, 3, padding="same", use_bias=False)(x)
        x = layers.BatchNormalization()(x)
        x = layers.ReLU()(x)
        x = layers.MaxPooling2D(2)(x)
        x = layers.Dropout(0.25)(x)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(128, activation="relu")(x)
    x = layers.Dropout(0.4)(x)
    outputs = layers.Dense(n_classes, activation="softmax")(x)

    model = models.Model(inputs, outputs, name="genreai_music_cnn")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model
