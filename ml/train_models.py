import os
import random
import numpy as np
import pandas as pd
import tensorflow as tf
import matplotlib.pyplot as plt

from pathlib import Path
from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import classification_report, confusion_matrix

from tensorflow.keras import layers, models
from tensorflow.keras.applications import EfficientNetB0
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint


# ============================================================
# 1. CONFIGURATION
# ============================================================

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
tf.random.set_seed(SEED)

IMG_SIZE = 224
BATCH_SIZE = 32
EPOCHS = 15

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "Dataset"
MODEL_DIR = BASE_DIR / "Models"
RESULT_DIR = BASE_DIR / "Results"

MODEL_DIR.mkdir(exist_ok=True)
RESULT_DIR.mkdir(exist_ok=True)


# ============================================================
# 2. LOAD DATA
# ============================================================

train_df = pd.read_csv(DATASET_DIR / "train_metadata.csv")
val_df = pd.read_csv(DATASET_DIR / "validation_metadata.csv")
test_df = pd.read_csv(DATASET_DIR / "test_metadata.csv")

print("=" * 60)
print("DATASET LOADED")
print("=" * 60)

print("Training images:", len(train_df))
print("Validation images:", len(val_df))
print("Test images:", len(test_df))


# ============================================================
# 3. IMAGE LOADING
# ============================================================

def load_image(path, label):
    image = tf.io.read_file(path)
    image = tf.image.decode_jpeg(image, channels=3)
    image = tf.image.resize(image, [IMG_SIZE, IMG_SIZE])
    image = tf.cast(image, tf.float32)

    return image, label


def create_dataset(df, label_column, training=False):

    paths = df["image_path"].values
    labels = df[label_column].values

    dataset = tf.data.Dataset.from_tensor_slices((paths, labels))

    if training:
        dataset = dataset.shuffle(
            buffer_size=len(df),
            seed=SEED,
            reshuffle_each_iteration=True
        )

    dataset = dataset.map(
        load_image,
        num_parallel_calls=tf.data.AUTOTUNE
    )

    dataset = dataset.batch(BATCH_SIZE)
    dataset = dataset.prefetch(tf.data.AUTOTUNE)

    return dataset


# ============================================================
# 4. DATA AUGMENTATION
# ============================================================

augmentation = tf.keras.Sequential([
    layers.RandomFlip("horizontal"),
    layers.RandomRotation(0.08),
    layers.RandomZoom(0.10),
    layers.RandomContrast(0.10)
])


# ============================================================
# 5. BUILD EFFICIENTNET MODEL
# ============================================================

def build_model(num_classes):

    inputs = layers.Input(
        shape=(IMG_SIZE, IMG_SIZE, 3)
    )

    x = augmentation(inputs)

    backbone = EfficientNetB0(
        include_top=False,
        weights="imagenet",
        input_tensor=x
    )

    # Start with frozen ImageNet backbone
    backbone.trainable = False

    x = backbone.output
    x = layers.GlobalAveragePooling2D()(x)

    x = layers.Dropout(0.35)(x)

    outputs = layers.Dense(
        num_classes,
        activation="softmax"
    )(x)

    model = models.Model(
        inputs=inputs,
        outputs=outputs
    )

    model.compile(
        optimizer=tf.keras.optimizers.Adam(
            learning_rate=0.001
        ),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )

    return model


# ============================================================
# 6. CLASS WEIGHTS
# ============================================================

def get_class_weights(labels):

    classes = np.unique(labels)

    weights = compute_class_weight(
        class_weight="balanced",
        classes=classes,
        y=labels
    )

    return {
        int(cls): float(weight)
        for cls, weight in zip(classes, weights)
    }


# ============================================================
# 7. TRAINING FUNCTION
# ============================================================

def train_model(
    train_df,
    val_df,
    test_df,
    label_column,
    num_classes,
    model_name
):

    print("\n")
    print("=" * 60)
    print(f"TRAINING: {model_name}")
    print("=" * 60)

    train_dataset = create_dataset(
        train_df,
        label_column,
        training=True
    )

    val_dataset = create_dataset(
        val_df,
        label_column,
        training=False
    )

    test_dataset = create_dataset(
        test_df,
        label_column,
        training=False
    )

    class_weights = get_class_weights(
        train_df[label_column].values
    )

    print("\nClass weights:")
    print(class_weights)

    model = build_model(num_classes)

    model.summary()

    summary_path = RESULT_DIR / f"{model_name}_summary.txt"

    with open(summary_path, "w", encoding="utf-8") as f:
        model.summary(print_fn=lambda x: f.write(x + "\n"))

    print(f"Model summary saved to: {summary_path}")

    model_path = MODEL_DIR / f"{model_name}.keras"

    callbacks = [

        ModelCheckpoint(
            filepath=model_path,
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
            min_lr=1e-6,
            verbose=1
        )
    ]

    history = model.fit(
        train_dataset,
        validation_data=val_dataset,
        epochs=EPOCHS,
        class_weight=class_weights,
        callbacks=callbacks
    )

    # --------------------------------------------------------
    # TEST EVALUATION
    # --------------------------------------------------------

    print("\nEvaluating on TEST SET...")

    test_loss, test_accuracy = model.evaluate(
        test_dataset,
        verbose=1
    )

    print(
        f"\nTest Loss: {test_loss:.4f}"
    )

    print(
        f"Test Accuracy: {test_accuracy:.4f}"
    )

    # --------------------------------------------------------
    # PREDICTIONS
    # --------------------------------------------------------

    y_true = []
    y_pred = []

    for images, labels in test_dataset:

        predictions = model.predict(
            images,
            verbose=0
        )

        predictions = np.argmax(
            predictions,
            axis=1
        )

        y_true.extend(labels.numpy())
        y_pred.extend(predictions)

    y_true = np.array(y_true)
    y_pred = np.array(y_pred)

    print("\nClassification Report:")

    print(
        classification_report(
            y_true,
            y_pred,
            digits=4
        )
    )

    print("\nConfusion Matrix:")

    cm = confusion_matrix(
        y_true,
        y_pred
    )

    print(cm)

    # --------------------------------------------------------
    # SAVE CONFUSION MATRIX
    # --------------------------------------------------------

    plt.figure(figsize=(8, 6))

    plt.imshow(cm)

    plt.title(
        f"{model_name} - Confusion Matrix"
    )

    plt.xlabel("Predicted")
    plt.ylabel("Actual")

    plt.colorbar()

    plt.tight_layout()

    plt.savefig(
        RESULT_DIR / f"{model_name}_confusion_matrix.png"
    )

    plt.close()

    # --------------------------------------------------------
    # SAVE TRAINING GRAPH
    # --------------------------------------------------------

    plt.figure(figsize=(8, 6))

    plt.plot(
        history.history["accuracy"],
        label="Training Accuracy"
    )

    plt.plot(
        history.history["val_accuracy"],
        label="Validation Accuracy"
    )

    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")

    plt.title(
        f"{model_name} - Accuracy"
    )

    plt.legend()

    plt.tight_layout()

    plt.savefig(
        RESULT_DIR / f"{model_name}_accuracy.png"
    )

    plt.close()

    print(
        f"\nModel saved to: {model_path}"
    )

    return model


# ============================================================
# 8. TRAIN 7-CLASS MODEL
# ============================================================

lesion_model = train_model(
    train_df=train_df,
    val_df=val_df,
    test_df=test_df,
    label_column="lesion_label",
    num_classes=7,
    model_name="lesion_model"
)


# ============================================================
# 9. TRAIN BINARY RISK MODEL
# ============================================================

risk_model = train_model(
    train_df=train_df,
    val_df=val_df,
    test_df=test_df,
    label_column="risk_label",
    num_classes=2,
    model_name="risk_model"
)


# ============================================================
# 10. COMPLETE
# ============================================================

print("\n")
print("=" * 60)
print("TRAINING COMPLETE")
print("=" * 60)

print("\nModels:")
print(MODEL_DIR / "lesion_model.keras")
print(MODEL_DIR / "risk_model.keras")

print("\nResults:")
print(RESULT_DIR)