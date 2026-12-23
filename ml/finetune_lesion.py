import os
import numpy as np
import pandas as pd
import tensorflow as tf

from pathlib import Path
from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import classification_report, confusion_matrix
from tensorflow.keras import models
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import (
    EarlyStopping,
    ReduceLROnPlateau,
    ModelCheckpoint
)


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_DIR = PROJECT_ROOT / "Dataset"
MODEL_DIR = PROJECT_ROOT / "Models"
RESULTS_DIR = PROJECT_ROOT / "Results"

TRAIN_CSV = DATASET_DIR / "train_metadata.csv"
VAL_CSV = DATASET_DIR / "validation_metadata.csv"
TEST_CSV = DATASET_DIR / "test_metadata.csv"

BASELINE_MODEL = MODEL_DIR / "lesion_model.keras"
FINETUNED_MODEL = MODEL_DIR / "lesion_model_finetuned.keras"

IMG_SIZE = 224
BATCH_SIZE = 32
EPOCHS = 15
LEARNING_RATE = 1e-5


# ============================================================
# DIRECTORIES
# ============================================================

MODEL_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


print("=" * 70)
print("EFFICIENTNET-B0 LESION MODEL FINE-TUNING")
print("=" * 70)


# ============================================================
# CHECK MODEL
# ============================================================

if not BASELINE_MODEL.exists():
    print()
    print("ERROR: Baseline model not found:")
    print(BASELINE_MODEL)
    raise SystemExit(1)


# ============================================================
# LOAD MODEL
# ============================================================

print()
print("Loading baseline model...")

model = tf.keras.models.load_model(BASELINE_MODEL)

print("Baseline model loaded successfully.")


# ============================================================
# FIND LAST CONVOLUTIONAL LAYER
# ============================================================

# Your EfficientNet layers are directly inside the model.
# We will fine-tune the upper part of these layers.

all_layers = model.layers

print()
print("Total model layers:", len(all_layers))


# Find the beginning of EfficientNet feature extractor
# using the stem convolution layer.

stem_index = None

for i, layer in enumerate(all_layers):
    if layer.name == "stem_conv":
        stem_index = i
        break


if stem_index is None:
    print()
    print("ERROR: stem_conv layer was not found.")
    raise SystemExit(1)


print("EfficientNet starts at layer index:", stem_index)


# ============================================================
# DETERMINE FINE-TUNING RANGE
# ============================================================

# Layers after stem_conv include the EfficientNet feature extractor.
# We freeze the lower 70% and fine-tune the upper 30%.

efficientnet_layers = all_layers[stem_index:]

total_layers = len(efficientnet_layers)

freeze_count = int(total_layers * 0.70)

print()
print("EfficientNet feature layers:", total_layers)
print("Layers to freeze:", freeze_count)
print("Upper layers to fine-tune:", total_layers - freeze_count)


# ============================================================
# SET TRAINABILITY
# ============================================================

for i, layer in enumerate(efficientnet_layers):

    if i < freeze_count:
        layer.trainable = False
    else:
        layer.trainable = True

    # Keep Batch Normalization frozen.
    if isinstance(layer, tf.keras.layers.BatchNormalization):
        layer.trainable = False


# Keep preprocessing layers frozen
for layer in all_layers[:stem_index]:
    layer.trainable = False


# ============================================================
# COMPILE
# ============================================================

model.compile(
    optimizer=Adam(learning_rate=LEARNING_RATE),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)


print()
print("=" * 70)
print("FINE-TUNING CONFIGURATION")
print("=" * 70)

print("Learning rate:", LEARNING_RATE)

print()
print("Trainable layers:")

trainable_count = 0
non_trainable_count = 0

for layer in model.layers:

    if layer.trainable:
        trainable_count += 1
    else:
        non_trainable_count += 1

print("Trainable layer count:", trainable_count)
print("Frozen layer count:", non_trainable_count)


# ============================================================
# LOAD METADATA
# ============================================================

print()
print("Loading metadata...")

train_df = pd.read_csv(TRAIN_CSV)
val_df = pd.read_csv(VAL_CSV)
test_df = pd.read_csv(TEST_CSV)

print("Training images:", len(train_df))
print("Validation images:", len(val_df))
print("Test images:", len(test_df))


# ============================================================
# IMAGE LOADING
# ============================================================

def load_image(path, label):

    image = tf.io.read_file(path)

    image = tf.image.decode_jpeg(
        image,
        channels=3
    )

    image = tf.image.resize(
        image,
        [IMG_SIZE, IMG_SIZE]
    )

    image = tf.cast(
        image,
        tf.float32
    )

    return image, label


# ============================================================
# PATHS AND LABELS
# ============================================================

train_paths = train_df["image_path"].astype(str).values
train_labels = train_df["lesion_label"].astype(np.int32).values

val_paths = val_df["image_path"].astype(str).values
val_labels = val_df["lesion_label"].astype(np.int32).values

test_paths = test_df["image_path"].astype(str).values
test_labels = test_df["lesion_label"].astype(np.int32).values


# ============================================================
# CREATE DATASETS
# ============================================================

train_ds = tf.data.Dataset.from_tensor_slices(
    (train_paths, train_labels)
)

val_ds = tf.data.Dataset.from_tensor_slices(
    (val_paths, val_labels)
)

test_ds = tf.data.Dataset.from_tensor_slices(
    (test_paths, test_labels)
)


train_ds = (
    train_ds
    .shuffle(
        len(train_paths),
        reshuffle_each_iteration=True
    )
    .map(
        load_image,
        num_parallel_calls=tf.data.AUTOTUNE
    )
    .batch(BATCH_SIZE)
    .prefetch(tf.data.AUTOTUNE)
)


val_ds = (
    val_ds
    .map(
        load_image,
        num_parallel_calls=tf.data.AUTOTUNE
    )
    .batch(BATCH_SIZE)
    .prefetch(tf.data.AUTOTUNE)
)


test_ds = (
    test_ds
    .map(
        load_image,
        num_parallel_calls=tf.data.AUTOTUNE
    )
    .batch(BATCH_SIZE)
    .prefetch(tf.data.AUTOTUNE)
)


# ============================================================
# CLASS WEIGHTS
# ============================================================

classes = np.unique(train_labels)

weights = compute_class_weight(
    class_weight="balanced",
    classes=classes,
    y=train_labels
)

class_weights = {
    int(cls): float(weight)
    for cls, weight in zip(classes, weights)
}

print()
print("Class weights:")
print(class_weights)


# ============================================================
# CALLBACKS
# ============================================================

checkpoint = ModelCheckpoint(
    FINETUNED_MODEL,
    monitor="val_accuracy",
    mode="max",
    save_best_only=True,
    verbose=1
)


early_stopping = EarlyStopping(
    monitor="val_accuracy",
    mode="max",
    patience=5,
    restore_best_weights=True,
    verbose=1
)


reduce_lr = ReduceLROnPlateau(
    monitor="val_loss",
    factor=0.3,
    patience=2,
    min_lr=1e-7,
    verbose=1
)


# ============================================================
# MODEL SUMMARY
# ============================================================

print()
print("=" * 70)
print("MODEL SUMMARY AFTER FINE-TUNING SETUP")
print("=" * 70)

model.summary()


# ============================================================
# TRAIN
# ============================================================

print()
print("=" * 70)
print("STARTING FINE-TUNING")
print("=" * 70)

history = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=[
        checkpoint,
        early_stopping,
        reduce_lr
    ],
    verbose=1
)


# ============================================================
# LOAD BEST MODEL
# ============================================================

print()
print("=" * 70)
print("LOADING BEST MODEL")
print("=" * 70)

if FINETUNED_MODEL.exists():

    model = tf.keras.models.load_model(
        FINETUNED_MODEL
    )

    print("Best fine-tuned model loaded successfully.")

else:

    print("Checkpoint not found.")
    print("Using current model.")


# ============================================================
# TEST EVALUATION
# ============================================================

print()
print("=" * 70)
print("TEST SET EVALUATION")
print("=" * 70)

test_loss, test_accuracy = model.evaluate(
    test_ds,
    verbose=1
)

print()
print(f"Test Loss     : {test_loss:.4f}")
print(f"Test Accuracy : {test_accuracy:.4f}")
print(f"Test Accuracy : {test_accuracy * 100:.2f}%")


# ============================================================
# PREDICTIONS
# ============================================================

print()
print("Generating predictions...")

predictions = model.predict(
    test_ds,
    verbose=1
)

predicted_labels = np.argmax(
    predictions,
    axis=1
)


# ============================================================
# CLASS NAMES
# ============================================================

class_names = [
    "akiec",
    "bcc",
    "bkl",
    "df",
    "mel",
    "nv",
    "vasc"
]


# ============================================================
# CLASSIFICATION REPORT
# ============================================================

report = classification_report(
    test_labels,
    predicted_labels,
    target_names=class_names,
    digits=4,
    zero_division=0
)

print()
print("=" * 70)
print("CLASSIFICATION REPORT")
print("=" * 70)

print(report)


# ============================================================
# CONFUSION MATRIX
# ============================================================

cm = confusion_matrix(
    test_labels,
    predicted_labels
)

print()
print("=" * 70)
print("CONFUSION MATRIX")
print("=" * 70)

print(cm)


# ============================================================
# SAVE REPORT
# ============================================================

report_file = (
    RESULTS_DIR /
    "lesion_finetuned_classification_report.txt"
)

with open(
    report_file,
    "w",
    encoding="utf-8"
) as f:

    f.write(
        "EfficientNet-B0 Fine-Tuned Lesion Model\n"
    )

    f.write("=" * 60 + "\n\n")

    f.write(
        f"Test Loss: {test_loss:.4f}\n"
    )

    f.write(
        f"Test Accuracy: {test_accuracy:.4f}\n"
    )

    f.write(
        f"Test Accuracy: {test_accuracy * 100:.2f}%\n\n"
    )

    f.write("Class Mapping:\n")

    for i, name in enumerate(class_names):

        f.write(
            f"{i} = {name}\n"
        )

    f.write(
        "\nClassification Report:\n"
    )

    f.write(report)

    f.write(
        "\nConfusion Matrix:\n"
    )

    f.write(str(cm))


# ============================================================
# SAVE TRAINING HISTORY
# ============================================================

history_file = (
    RESULTS_DIR /
    "lesion_finetuned_training_history.csv"
)

pd.DataFrame(
    history.history
).to_csv(
    history_file,
    index=False
)


# ============================================================
# SAVE CONFUSION MATRIX
# ============================================================

cm_file = (
    RESULTS_DIR /
    "lesion_finetuned_confusion_matrix.csv"
)

pd.DataFrame(
    cm,
    index=class_names,
    columns=class_names
).to_csv(cm_file)


# ============================================================
# FINAL OUTPUT
# ============================================================

print()
print("=" * 70)
print("FINE-TUNING COMPLETED")
print("=" * 70)

print()
print("Original model preserved:")
print(BASELINE_MODEL)

print()
print("New fine-tuned model:")
print(FINETUNED_MODEL)

print()
print("Classification report:")
print(report_file)

print()
print("Training history:")
print(history_file)

print()
print("Confusion matrix:")
print(cm_file)

print()
print("Medical safety:")
print(
    "This AI system provides preliminary lesion/risk "
    "indication only and is not a medical diagnosis."
)

print()
print("=" * 70)