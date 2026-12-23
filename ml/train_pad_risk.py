import os
import random
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf

from sklearn.metrics import classification_report, confusion_matrix
from sklearn.utils.class_weight import compute_class_weight

from tensorflow.keras import layers, models


# ============================================================
# SETTINGS
# ============================================================

SEED = 42
IMG_SIZE = 224
BATCH_SIZE = 32
EPOCHS = 15
LEARNING_RATE = 1e-3

BASE_DIR = Path(__file__).resolve().parent.parent

TRAIN_CSV = BASE_DIR / "Dataset" / "PAD_UFES_20" / "prepared" / "train_metadata.csv"
VAL_CSV = BASE_DIR / "Dataset" / "PAD_UFES_20" / "prepared" / "validation_metadata.csv"
TEST_CSV = BASE_DIR / "Dataset" / "PAD_UFES_20" / "prepared" / "test_metadata.csv"

MODEL_DIR = BASE_DIR / "Models"
RESULTS_DIR = BASE_DIR / "Results"

MODEL_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

MODEL_PATH = MODEL_DIR / "pad_risk_model.keras"
SUMMARY_PATH = RESULTS_DIR / "pad_risk_model_summary.txt"
EVALUATION_PATH = RESULTS_DIR / "pad_risk_model_evaluation.txt"


# ============================================================
# REPRODUCIBILITY
# ============================================================

random.seed(SEED)
np.random.seed(SEED)
tf.random.set_seed(SEED)


# ============================================================
# HEADER
# ============================================================

print("=" * 70)
print("PAD-UFES-20 BINARY PRELIMINARY RISK MODEL")
print("=" * 70)


# ============================================================
# LOAD METADATA
# ============================================================

train_df = pd.read_csv(TRAIN_CSV)
val_df = pd.read_csv(VAL_CSV)
test_df = pd.read_csv(TEST_CSV)

print("\nDataset sizes:")
print(f"Training:   {len(train_df)}")
print(f"Validation: {len(val_df)}")
print(f"Test:       {len(test_df)}")


# ============================================================
# CHECK REQUIRED COLUMNS
# ============================================================

required_columns = ["image_path", "risk_label"]

for df_name, df in [
    ("Training", train_df),
    ("Validation", val_df),
    ("Test", test_df),
]:
    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{df_name} metadata is missing columns: {missing_columns}"
        )


# ============================================================
# CHECK IMAGE PATHS
# ============================================================

print("\nChecking image paths...")

for name, df in [
    ("Training", train_df),
    ("Validation", val_df),
    ("Test", test_df),
]:
    missing = sum(
        not Path(str(path)).exists()
        for path in df["image_path"]
    )

    print(f"{name} missing images: {missing}")

    if missing > 0:
        raise FileNotFoundError(
            f"{name} contains {missing} missing image files."
        )


# ============================================================
# RISK LABEL DESCRIPTION
# ============================================================

print("\nRisk label definition:")
print("0 = Lower-risk / less concerning")
print("1 = Higher-risk / concerning")

print("\nRisk distribution:")

for name, df in [
    ("Training", train_df),
    ("Validation", val_df),
    ("Test", test_df),
]:
    counts = df["risk_label"].value_counts().sort_index()

    print(
        f"{name}: "
        f"0={counts.get(0, 0)}, "
        f"1={counts.get(1, 0)}"
    )


# ============================================================
# CLASS WEIGHTS
# ============================================================

train_labels = train_df["risk_label"].astype(int).values

classes = np.array([0, 1])

weights = compute_class_weight(
    class_weight="balanced",
    classes=classes,
    y=train_labels
)

class_weights = {
    int(class_id): float(weight)
    for class_id, weight in zip(classes, weights)
}

print("\nClass weights:")
print(f"0 Lower-risk:              {class_weights[0]:.4f}")
print(f"1 Higher-risk / concerning: {class_weights[1]:.4f}")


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
# DATASETS
# ============================================================

train_paths = train_df["image_path"].astype(str).values
train_labels = train_df["risk_label"].astype(int).values

val_paths = val_df["image_path"].astype(str).values
val_labels = val_df["risk_label"].astype(int).values

test_paths = test_df["image_path"].astype(str).values
test_labels = test_df["risk_label"].astype(int).values


train_ds = tf.data.Dataset.from_tensor_slices(
    (train_paths, train_labels)
)

train_ds = train_ds.shuffle(
    buffer_size=len(train_paths),
    seed=SEED,
    reshuffle_each_iteration=True
)

train_ds = train_ds.map(
    load_image,
    num_parallel_calls=tf.data.AUTOTUNE
)


val_ds = tf.data.Dataset.from_tensor_slices(
    (val_paths, val_labels)
)

val_ds = val_ds.map(
    load_image,
    num_parallel_calls=tf.data.AUTOTUNE
)


test_ds = tf.data.Dataset.from_tensor_slices(
    (test_paths, test_labels)
)

test_ds = test_ds.map(
    load_image,
    num_parallel_calls=tf.data.AUTOTUNE
)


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
    name="risk_augmentation"
)


# ============================================================
# BUILD MODEL
# ============================================================

print("\nBuilding EfficientNetB0 risk model...")

base_model = tf.keras.applications.EfficientNetB0(
    include_top=False,
    weights="imagenet",
    input_shape=(IMG_SIZE, IMG_SIZE, 3)
)

# Freeze pretrained backbone for baseline risk training.
base_model.trainable = False


inputs = layers.Input(
    shape=(IMG_SIZE, IMG_SIZE, 3),
    name="image"
)

x = augmentation(inputs)

x = base_model(
    x,
    training=False
)

x = layers.GlobalAveragePooling2D(
    name="global_average_pooling"
)(x)

x = layers.Dropout(
    0.35,
    name="dropout"
)(x)

outputs = layers.Dense(
    2,
    activation="softmax",
    name="risk_output"
)(x)


model = models.Model(
    inputs=inputs,
    outputs=outputs,
    name="PAD_UFES20_Risk_Model"
)


# ============================================================
# COMPILE
# ============================================================

model.compile(
    optimizer=tf.keras.optimizers.Adam(
        learning_rate=LEARNING_RATE
    ),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)


# ============================================================
# SAVE MODEL SUMMARY
# ============================================================

summary_lines = []

model.summary(
    print_fn=lambda line: summary_lines.append(line)
)

with open(
    SUMMARY_PATH,
    "w",
    encoding="utf-8"
) as f:

    f.write(
        "PAD-UFES-20 BINARY PRELIMINARY RISK MODEL\n"
    )

    f.write("=" * 70 + "\n\n")

    f.write(
        "Risk label definition:\n"
    )

    f.write(
        "0 = Lower-risk / less concerning\n"
    )

    f.write(
        "1 = Higher-risk / concerning\n\n"
    )

    f.write(
        "Project-specific grouping:\n"
    )

    f.write(
        "Higher-risk / concerning: MEL, BCC, SCC, ACK\n"
    )

    f.write(
        "Lower-risk / less concerning: NEV, SEK\n\n"
    )

    f.write(
        "Model architecture:\n"
    )

    f.write(
        "EfficientNetB0 + GlobalAveragePooling2D + Dropout + Dense(2)\n\n"
    )

    f.write(
        "\n".join(summary_lines)
    )


print("\nModel summary saved to:")
print(SUMMARY_PATH)


# ============================================================
# CALLBACKS
# ============================================================

checkpoint = tf.keras.callbacks.ModelCheckpoint(
    filepath=str(MODEL_PATH),
    monitor="val_loss",
    save_best_only=True,
    mode="min",
    verbose=1
)

early_stopping = tf.keras.callbacks.EarlyStopping(
    monitor="val_loss",
    patience=4,
    mode="min",
    restore_best_weights=True,
    verbose=1
)

reduce_lr = tf.keras.callbacks.ReduceLROnPlateau(
    monitor="val_loss",
    factor=0.3,
    patience=2,
    min_lr=1e-7,
    verbose=1
)


# ============================================================
# TRAIN
# ============================================================

print("\n")
print("=" * 70)
print("STARTING PAD-UFES-20 RISK MODEL TRAINING")
print("=" * 70)

history = model.fit(
    train_ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE),
    validation_data=val_ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE),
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

print("\nLoading best risk model...")

best_model = tf.keras.models.load_model(
    MODEL_PATH
)


# ============================================================
# TEST EVALUATION
# ============================================================

print("\n")
print("=" * 70)
print("TEST EVALUATION")
print("=" * 70)

test_loss, test_accuracy = best_model.evaluate(
    test_ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE),
    verbose=1
)

print(f"\nTest Loss: {test_loss:.4f}")
print(f"Test Accuracy: {test_accuracy * 100:.2f}%")


# ============================================================
# PREDICTIONS
# ============================================================

print("\nGenerating predictions...")

probabilities = best_model.predict(
    test_ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE),
    verbose=1
)

predictions = np.argmax(
    probabilities,
    axis=1
)


# ============================================================
# CLASSIFICATION REPORT
# ============================================================

class_names = [
    "Lower-risk / less concerning",
    "Higher-risk / concerning"
]

report = classification_report(
    test_labels,
    predictions,
    labels=[0, 1],
    target_names=class_names,
    digits=4,
    zero_division=0
)

cm = confusion_matrix(
    test_labels,
    predictions,
    labels=[0, 1]
)

print("\nClassification Report:")
print(report)

print("Confusion Matrix:")
print(cm)


# ============================================================
# SAVE EVALUATION
# ============================================================

with open(
    EVALUATION_PATH,
    "w",
    encoding="utf-8"
) as f:

    f.write(
        "PAD-UFES-20 BINARY PRELIMINARY RISK MODEL EVALUATION\n"
    )

    f.write("=" * 70 + "\n\n")

    f.write(
        "Risk label definition:\n"
    )

    f.write(
        "0 = Lower-risk / less concerning\n"
    )

    f.write(
        "1 = Higher-risk / concerning\n\n"
    )

    f.write(
        "Project-specific grouping:\n"
    )

    f.write(
        "Higher-risk / concerning: MEL, BCC, SCC, ACK\n"
    )

    f.write(
        "Lower-risk / less concerning: NEV, SEK\n\n"
    )

    f.write(
        f"Test Loss: {test_loss:.4f}\n"
    )

    f.write(
        f"Test Accuracy: {test_accuracy * 100:.2f}%\n\n"
    )

    f.write(
        "Classification Report:\n"
    )

    f.write(report)

    f.write(
        "\nConfusion Matrix:\n"
    )

    f.write(
        np.array2string(cm)
    )

    f.write(
        "\n\nIMPORTANT:\n"
    )

    f.write(
        "This is a project-specific preliminary risk-indication model.\n"
    )

    f.write(
        "It is not a medical diagnosis or a clinical cancer detector.\n"
    )


# ============================================================
# COMPLETE
# ============================================================

print("\n")
print("=" * 70)
print("PAD-UFES-20 RISK MODEL TRAINING COMPLETE")
print("=" * 70)

print("\nBest model:")
print(MODEL_PATH)

print("\nModel summary:")
print(SUMMARY_PATH)

print("\nEvaluation:")
print(EVALUATION_PATH)

print("\n")