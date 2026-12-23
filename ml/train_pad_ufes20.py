import os
import random
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf

from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import classification_report, confusion_matrix

from tensorflow.keras import layers, models
from tensorflow.keras.applications import EfficientNetB0
from tensorflow.keras.callbacks import (
    EarlyStopping,
    ReduceLROnPlateau,
    ModelCheckpoint
)


# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42
IMG_SIZE = 224
BATCH_SIZE = 32
EPOCHS = 15

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_DIR = (
    PROJECT_ROOT /
    "Dataset" /
    "PAD_UFES_20" /
    "prepared"
)

MODELS_DIR = (
    PROJECT_ROOT /
    "Models"
)

RESULTS_DIR = (
    PROJECT_ROOT /
    "Results"
)

MODELS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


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

CLASS_TO_INDEX = {
    name: index
    for index, name in enumerate(CLASS_NAMES)
}


# ============================================================
# LOAD METADATA
# ============================================================

print("\n" + "=" * 70)
print("PAD-UFES-20 CLINICAL IMAGE MODEL TRAINING")
print("=" * 70)

train_df = pd.read_csv(
    DATASET_DIR /
    "train_metadata.csv"
)

val_df = pd.read_csv(
    DATASET_DIR /
    "validation_metadata.csv"
)

test_df = pd.read_csv(
    DATASET_DIR /
    "test_metadata.csv"
)

print("\nDataset sizes:")

print(
    "Training:",
    len(train_df)
)

print(
    "Validation:",
    len(val_df)
)

print(
    "Test:",
    len(test_df)
)


# ============================================================
# CREATE NUMERIC LABELS
# ============================================================

train_df["label"] = (
    train_df["clinical_label"]
    .map(CLASS_TO_INDEX)
)

val_df["label"] = (
    val_df["clinical_label"]
    .map(CLASS_TO_INDEX)
)

test_df["label"] = (
    test_df["clinical_label"]
    .map(CLASS_TO_INDEX)
)


# ============================================================
# VERIFY IMAGE PATHS
# ============================================================

print("\nChecking image paths...")

for name, dataframe in [
    ("Training", train_df),
    ("Validation", val_df),
    ("Test", test_df)
]:

    missing = sum(
        not Path(path).exists()
        for path in dataframe["image_path"]
    )

    print(
        f"{name} missing images: {missing}"
    )

    if missing > 0:
        raise FileNotFoundError(
            f"{name} contains missing image files."
        )


# ============================================================
# IMAGE LOADING FUNCTION
# ============================================================

def load_image(path, label):

    image = tf.io.read_file(
        path
    )

    image = tf.image.decode_image(
        image,
        channels=3,
        expand_animations=False
    )

    image.set_shape(
        [None, None, 3]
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
# CREATE DATASET
# ============================================================

def create_dataset(
    dataframe,
    shuffle=False
):

    paths = dataframe[
        "image_path"
    ].values

    labels = dataframe[
        "label"
    ].astype(
        np.int32
    ).values

    dataset = tf.data.Dataset.from_tensor_slices(
        (paths, labels)
    )

    dataset = dataset.map(
        load_image,
        num_parallel_calls=tf.data.AUTOTUNE
    )

    if shuffle:

        dataset = dataset.shuffle(
            buffer_size=len(dataframe),
            seed=SEED
        )

    dataset = dataset.batch(
        BATCH_SIZE
    )

    dataset = dataset.prefetch(
        tf.data.AUTOTUNE
    )

    return dataset


train_ds = create_dataset(
    train_df,
    shuffle=True
)

val_ds = create_dataset(
    val_df
)

test_ds = create_dataset(
    test_df
)


# ============================================================
# CLASS WEIGHTS
# ============================================================

class_weights_array = compute_class_weight(
    class_weight="balanced",
    classes=np.arange(NUM_CLASSES),
    y=train_df["label"].values
)

class_weights = {
    index: float(weight)
    for index, weight in enumerate(
        class_weights_array
    )
}

print("\nClass weights:")

for index, weight in class_weights.items():

    print(
        f"{index} ({CLASS_NAMES[index]}): "
        f"{weight:.4f}"
    )


# ============================================================
# DATA AUGMENTATION
# ============================================================

augmentation = tf.keras.Sequential(
    [
        layers.RandomFlip(
            "horizontal"
        ),

        layers.RandomRotation(
            0.08
        ),

        layers.RandomZoom(
            0.10
        ),

        layers.RandomContrast(
            0.10
        ),
    ],
    name="clinical_augmentation"
)


# ============================================================
# BUILD MODEL
# ============================================================

print("\nBuilding EfficientNet-B0 model...")

base_model = EfficientNetB0(
    include_top=False,
    weights="imagenet",
    input_shape=(
        IMG_SIZE,
        IMG_SIZE,
        3
    )
)

# Baseline training:
# freeze EfficientNet backbone

base_model.trainable = False


inputs = layers.Input(
    shape=(
        IMG_SIZE,
        IMG_SIZE,
        3
    ),
    name="clinical_image"
)

x = augmentation(
    inputs
)

x = base_model(
    x,
    training=False
)

x = layers.GlobalAveragePooling2D()(
    x
)

x = layers.Dropout(
    0.35
)(
    x
)

outputs = layers.Dense(
    NUM_CLASSES,
    activation="softmax",
    name="clinical_prediction"
)(
    x
)

model = models.Model(
    inputs,
    outputs,
    name="PAD_UFES20_Clinical_Model"
)


# ============================================================
# COMPILE
# ============================================================

model.compile(
    optimizer=tf.keras.optimizers.Adam(
        learning_rate=0.001
    ),

    loss=(
        "sparse_categorical_crossentropy"
    ),

    metrics=[
        "accuracy"
    ]
)


# ============================================================
# MODEL SUMMARY
# ============================================================

summary_path = (
    RESULTS_DIR /
    "clinical_model_summary.txt"
)

with open(
    summary_path,
    "w",
    encoding="utf-8"
) as file:

    model.summary(
        print_fn=lambda line:
        file.write(line + "\n")
    )

print(
    "\nModel summary saved to:"
)

print(
    summary_path
)


# ============================================================
# CALLBACKS
# ============================================================

model_path = (
    MODELS_DIR /
    "clinical_model.keras"
)

callbacks = [

    ModelCheckpoint(
        filepath=str(model_path),
        monitor="val_loss",
        save_best_only=True,
        verbose=1
    ),

    EarlyStopping(
        monitor="val_loss",
        patience=4,
        restore_best_weights=True,
        verbose=1
    ),

    ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.3,
        patience=2,
        min_lr=1e-7,
        verbose=1
    )
]


# ============================================================
# TRAIN
# ============================================================

print("\n" + "=" * 70)
print("STARTING TRAINING")
print("=" * 70)

history = model.fit(
    train_ds,

    validation_data=val_ds,

    epochs=EPOCHS,

    class_weight=class_weights,

    callbacks=callbacks
)


# ============================================================
# LOAD BEST MODEL
# ============================================================

print("\nLoading best clinical model...")

model = tf.keras.models.load_model(
    model_path
)


# ============================================================
# TEST EVALUATION
# ============================================================

print("\n" + "=" * 70)
print("TEST EVALUATION")
print("=" * 70)

test_loss, test_accuracy = model.evaluate(
    test_ds,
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

predictions = model.predict(
    test_ds,
    verbose=1
)

predicted_labels = np.argmax(
    predictions,
    axis=1
)

true_labels = test_df[
    "label"
].values


# ============================================================
# CLASSIFICATION REPORT
# ============================================================

report = classification_report(
    true_labels,
    predicted_labels,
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

cm = confusion_matrix(
    true_labels,
    predicted_labels,
    labels=np.arange(NUM_CLASSES)
)

print("\nConfusion Matrix:")

print(cm)


# ============================================================
# SAVE EVALUATION
# ============================================================

evaluation_path = (
    RESULTS_DIR /
    "clinical_model_evaluation.txt"
)

with open(
    evaluation_path,
    "w",
    encoding="utf-8"
) as file:

    file.write(
        "PAD-UFES-20 Clinical Image Model\n"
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
        "Class Mapping:\n"
    )

    for index, name in enumerate(
        CLASS_NAMES
    ):

        file.write(
            f"{index}: {name}\n"
        )

    file.write(
        "\nClassification Report:\n"
    )

    file.write(
        report
    )

    file.write(
        "\nConfusion Matrix:\n"
    )

    file.write(
        str(cm)
    )


# ============================================================
# SAVE TRAINING HISTORY
# ============================================================

history_path = (
    RESULTS_DIR /
    "clinical_training_history.csv"
)

pd.DataFrame(
    history.history
).to_csv(
    history_path,
    index=False
)


# ============================================================
# FINAL OUTPUT
# ============================================================

print("\n" + "=" * 70)
print("TRAINING COMPLETE")
print("=" * 70)

print(
    "\nBest model:"
)

print(
    model_path
)

print(
    "\nModel summary:"
)

print(
    summary_path
)

print(
    "\nEvaluation:"
)

print(
    evaluation_path
)

print(
    "\nTraining history:"
)

print(
    history_path
)

print("\n" + "=" * 70)