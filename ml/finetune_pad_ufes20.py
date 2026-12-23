import os
import random
import numpy as np
import pandas as pd
import tensorflow as tf

from pathlib import Path
from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import classification_report, confusion_matrix

from tensorflow.keras import layers, models
from tensorflow.keras.applications import EfficientNetB0
from tensorflow.keras.callbacks import (
    EarlyStopping,
    ReduceLROnPlateau,
    ModelCheckpoint
)
from tensorflow.keras.optimizers import Adam


# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42

IMG_SIZE = 224
BATCH_SIZE = 32
EPOCHS = 15

LEARNING_RATE = 1e-5

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "Dataset" / "PAD_UFES_20" / "prepared"
MODEL_DIR = PROJECT_ROOT / "Models"
RESULTS_DIR = PROJECT_ROOT / "Results"

BASE_MODEL_PATH = MODEL_DIR / "clinical_model.keras"
FINETUNED_MODEL_PATH = MODEL_DIR / "clinical_model_finetuned.keras"

SUMMARY_PATH = RESULTS_DIR / "clinical_model_finetuned_summary.txt"
EVALUATION_PATH = RESULTS_DIR / "clinical_model_finetuned_evaluation.txt"
HISTORY_PATH = RESULTS_DIR / "clinical_finetuning_history.csv"


# ============================================================
# REPRODUCIBILITY
# ============================================================

os.environ["PYTHONHASHSEED"] = str(SEED)

random.seed(SEED)
np.random.seed(SEED)
tf.random.set_seed(SEED)


# ============================================================
# CLASS MAPPING
# ============================================================

CLASS_NAMES = [
    "ack",
    "bcc",
    "mel",
    "nev",
    "scc",
    "sek"
]

NUM_CLASSES = len(CLASS_NAMES)


# ============================================================
# LOAD METADATA
# ============================================================

def load_metadata(filename):

    path = DATA_DIR / filename

    df = pd.read_csv(path)

    required_columns = ["image_path", "clinical_label"]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Required column '{column}' not found in {path}"
            )

    return df


train_df = load_metadata("train_metadata.csv")
val_df = load_metadata("validation_metadata.csv")
test_df = load_metadata("test_metadata.csv")


print("=" * 70)
print("PAD-UFES-20 CLINICAL MODEL FINE-TUNING")
print("=" * 70)

print("\nDataset sizes:")
print(f"Training:   {len(train_df)}")
print(f"Validation: {len(val_df)}")
print(f"Test:       {len(test_df)}")


# ============================================================
# CHECK IMAGE PATHS
# ============================================================

def check_paths(df, name):

    missing = []

    for path in df["image_path"]:
        if not Path(path).exists():
            missing.append(path)

    print(f"{name} missing images: {len(missing)}")

    if missing:
        print("\nFirst missing image:")
        print(missing[0])
        raise FileNotFoundError(
            f"{len(missing)} images are missing from {name}."
        )


print("\nChecking image paths...")

check_paths(train_df, "Training")
check_paths(val_df, "Validation")
check_paths(test_df, "Test")


# ============================================================
# LABEL ENCODING
# ============================================================

class_to_index = {
    name: index
    for index, name in enumerate(CLASS_NAMES)
}


def encode_labels(df):

    labels = []

    for label in df["clinical_label"]:

        if label not in class_to_index:
            raise ValueError(
                f"Unknown clinical label: {label}"
            )

        labels.append(class_to_index[label])

    return np.array(labels, dtype=np.int32)


train_labels = encode_labels(train_df)
val_labels = encode_labels(val_df)
test_labels = encode_labels(test_df)


# ============================================================
# CLASS WEIGHTS
# ============================================================

class_weights_array = compute_class_weight(
    class_weight="balanced",
    classes=np.arange(NUM_CLASSES),
    y=train_labels
)

class_weights = {
    index: float(weight)
    for index, weight in enumerate(class_weights_array)
}


print("\nClass weights:")

for index, name in enumerate(CLASS_NAMES):
    print(
        f"{index} {name}: "
        f"{class_weights[index]:.4f}"
    )


# ============================================================
# IMAGE LOADING
# ============================================================

def load_image(path, label):

    image = tf.io.read_file(path)

    image = tf.image.decode_image(
        image,
        channels=3,
        expand_animations=False
    )

    image.set_shape([None, None, 3])

    image = tf.image.resize(
        image,
        [IMG_SIZE, IMG_SIZE]
    )

    image = tf.cast(image, tf.float32)

    return image, label


# ============================================================
# DATA AUGMENTATION
# ============================================================

augmentation = tf.keras.Sequential(
    [
        layers.RandomFlip("horizontal"),
        layers.RandomRotation(0.08),
        layers.RandomZoom(0.10),
        layers.RandomContrast(0.10),
    ],
    name="clinical_augmentation"
)


# ============================================================
# DATASET CREATION
# ============================================================

def create_dataset(df, labels, training=False):

    paths = df["image_path"].astype(str).values

    dataset = tf.data.Dataset.from_tensor_slices(
        (paths, labels)
    )

    if training:
        dataset = dataset.shuffle(
            len(df),
            seed=SEED,
            reshuffle_each_iteration=True
        )

    dataset = dataset.map(
        load_image,
        num_parallel_calls=tf.data.AUTOTUNE
    )

    if training:

        dataset = dataset.map(
            lambda image, label:
            (augmentation(image, training=True), label),
            num_parallel_calls=tf.data.AUTOTUNE
        )

    dataset = dataset.batch(BATCH_SIZE)

    dataset = dataset.prefetch(
        tf.data.AUTOTUNE
    )

    return dataset


train_dataset = create_dataset(
    train_df,
    train_labels,
    training=True
)

val_dataset = create_dataset(
    val_df,
    val_labels,
    training=False
)

test_dataset = create_dataset(
    test_df,
    test_labels,
    training=False
)


# ============================================================
# LOAD BASE CLINICAL MODEL
# ============================================================

print("\nLoading base clinical model...")

if not BASE_MODEL_PATH.exists():

    raise FileNotFoundError(
        f"Base model not found:\n{BASE_MODEL_PATH}"
    )

model = tf.keras.models.load_model(
    BASE_MODEL_PATH
)

print("Base clinical model loaded successfully.")


# ============================================================
# FIND EFFICIENTNET BACKBONE
# ============================================================

backbone = None

for layer in model.layers:

    if isinstance(layer, tf.keras.Model):

        if "efficientnet" in layer.name.lower():

            backbone = layer
            break


if backbone is None:

    raise RuntimeError(
        "Could not find EfficientNet backbone."
    )


print(f"\nEfficientNet backbone found: {backbone.name}")


# ============================================================
# FINE-TUNING STRATEGY
# ============================================================

print("\nConfiguring fine-tuning...")

# First freeze everything
backbone.trainable = True

total_layers = len(backbone.layers)

# Freeze approximately lower 70%
freeze_until = int(total_layers * 0.70)

for index, layer in enumerate(backbone.layers):

    if index < freeze_until:

        layer.trainable = False

    else:

        layer.trainable = True

    # Keep BatchNormalization frozen
    if isinstance(layer, layers.BatchNormalization):

        layer.trainable = False


trainable_count = sum(
    1 for layer in backbone.layers
    if layer.trainable
)

print(f"Total EfficientNet layers: {total_layers}")
print(f"Frozen lower layers: {freeze_until}")
print(f"Trainable upper layers: {trainable_count}")
print("BatchNormalization layers kept frozen.")


# ============================================================
# COMPILE
# ============================================================

model.compile(
    optimizer=Adam(
        learning_rate=LEARNING_RATE
    ),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)


# ============================================================
# SAVE MODEL SUMMARY
# ============================================================

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

with open(
    SUMMARY_PATH,
    "w",
    encoding="utf-8"
) as file:

    model.summary(
        print_fn=lambda line:
        file.write(line + "\n")
    )

print(
    f"\nModel summary saved to:\n{SUMMARY_PATH}"
)


# ============================================================
# CALLBACKS
# ============================================================

checkpoint = ModelCheckpoint(
    filepath=str(FINETUNED_MODEL_PATH),
    monitor="val_loss",
    save_best_only=True,
    verbose=1
)

early_stopping = EarlyStopping(
    monitor="val_loss",
    patience=4,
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
# START FINE-TUNING
# ============================================================

print("\n")
print("=" * 70)
print("STARTING PAD-UFES-20 FINE-TUNING")
print("=" * 70)

history = model.fit(
    train_dataset,
    validation_data=val_dataset,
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
# SAVE TRAINING HISTORY
# ============================================================

history_df = pd.DataFrame(
    history.history
)

history_df.to_csv(
    HISTORY_PATH,
    index=False
)

print(
    f"\nTraining history saved to:\n{HISTORY_PATH}"
)


# ============================================================
# LOAD BEST MODEL
# ============================================================

print("\nLoading best fine-tuned clinical model...")

best_model = tf.keras.models.load_model(
    FINETUNED_MODEL_PATH
)


# ============================================================
# TEST EVALUATION
# ============================================================

print("\n")
print("=" * 70)
print("TEST EVALUATION")
print("=" * 70)

test_loss, test_accuracy = best_model.evaluate(
    test_dataset,
    verbose=1
)

print(
    f"\nTest Loss: {test_loss:.4f}"
)

print(
    f"Test Accuracy: {test_accuracy * 100:.2f}%"
)


# ============================================================
# PREDICTIONS
# ============================================================

print("\nGenerating predictions...")

probabilities = best_model.predict(
    test_dataset,
    verbose=1
)

predictions = np.argmax(
    probabilities,
    axis=1
)


# ============================================================
# CLASSIFICATION REPORT
# ============================================================

report = classification_report(
    test_labels,
    predictions,
    labels=np.arange(NUM_CLASSES),
    target_names=CLASS_NAMES,
    digits=4,
    zero_division=0
)

print("\nClassification Report:")
print(report)


# ============================================================
# CONFUSION MATRIX
# ============================================================

matrix = confusion_matrix(
    test_labels,
    predictions,
    labels=np.arange(NUM_CLASSES)
)

print("\nConfusion Matrix:")
print(matrix)


# ============================================================
# SAVE EVALUATION
# ============================================================

with open(
    EVALUATION_PATH,
    "w",
    encoding="utf-8"
) as file:

    file.write(
        "PAD-UFES-20 FINE-TUNED CLINICAL MODEL\n"
    )

    file.write(
        "=" * 70 + "\n\n"
    )

    file.write(
        f"Test Loss: {test_loss:.4f}\n"
    )

    file.write(
        f"Test Accuracy: "
        f"{test_accuracy * 100:.2f}%\n\n"
    )

    file.write(
        "Classification Report:\n"
    )

    file.write(report)

    file.write(
        "\n\nConfusion Matrix:\n"
    )

    file.write(
        np.array2string(matrix)
    )


# ============================================================
# COMPLETE
# ============================================================

print("\n")
print("=" * 70)
print("FINE-TUNING COMPLETE")
print("=" * 70)

print(
    f"\nBest model:\n{FINETUNED_MODEL_PATH}"
)

print(
    f"\nModel summary:\n{SUMMARY_PATH}"
)

print(
    f"\nEvaluation:\n{EVALUATION_PATH}"
)

print(
    f"\nTraining history:\n{HISTORY_PATH}"
)

print("\n" + "=" * 70)