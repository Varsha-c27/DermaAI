# Creating image paths
import pandas as pd
import os
import glob
import cv2
import numpy as np
# Load CSV file
df = pd.read_csv("Dataset/HAM10000_metadata.csv")

# Check if it is loaded
print(df.head())

image_paths = []

for image_id in df["image_id"]:
    
    path1 = "Dataset/HAM10000_images_part_1/" + image_id + ".jpg"
    path2 = "Dataset/HAM10000_images_part_2/" + image_id + ".jpg"

    if os.path.exists(path1):
        image_paths.append(path1)
    else:
        image_paths.append(path2)


# Add the paths to the dataframe
df["path"] = image_paths


print("\nImage paths created successfully!")
print(df[["image_id","path"]].head())

import cv2
import numpy as np

SIZE = 28
image_data = []

for path in df["path"]:
    img = cv2.imread(path)

    if img is None:
        continue

    img = cv2.resize(img, (SIZE, SIZE))
    image_data.append(img)

print("Total images loaded =", len(image_data))
X = np.array(image_data)

print("Shape =", X.shape)
X = X / 255.0

print(X.min())
print(X.max())
from sklearn.preprocessing import LabelEncoder

le = LabelEncoder()

y = le.fit_transform(df["dx"])

print("Classes =", le.classes_)
print("y shape =", y.shape)
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("X_train =", X_train.shape)
print("X_test =", X_test.shape)
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D
from tensorflow.keras.layers import MaxPooling2D
from tensorflow.keras.layers import Flatten
from tensorflow.keras.layers import Dense
from tensorflow.keras.layers import Dropout

model = Sequential()

model.add(Conv2D(32, (3,3),
                 activation='relu',
                 input_shape=(28,28,3)))

model.add(MaxPooling2D((2,2)))

model.add(Conv2D(64, (3,3),
                 activation='relu'))

model.add(MaxPooling2D((2,2)))

model.add(Flatten())

model.add(Dense(128,
                activation='relu'))

model.add(Dropout(0.5))

model.add(Dense(7,
                activation='softmax'))

model.summary()
model.compile(
    optimizer='adam',
    loss='sparse_categorical_crossentropy',
    metrics=['accuracy']
)

print("Model compiled successfully!")
history = model.fit(
    X_train,
    y_train,
    epochs=10,
    batch_size=32,
    validation_split=0.2
)
# STEP 1
# Accuracy graph

import matplotlib.pyplot as plt

plt.figure()
plt.plot(history.history["accuracy"])
plt.plot(history.history["val_accuracy"])
plt.title("Model Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend(["Training","Validation"])
plt.show()
# STEP 2
# Loss graph

plt.figure()
plt.plot(history.history["loss"])
plt.plot(history.history["val_loss"])
plt.title("Model Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.legend(["Training","Validation"])
plt.show()

loss, accuracy = model.evaluate(
    X_test,
    y_test
)

print("Test Accuracy =", accuracy)
# STEP 3
# Confusion Matrix

from sklearn.metrics import confusion_matrix
import numpy as np

y_pred = model.predict(X_test)

y_pred = np.argmax(y_pred,axis=1)

cm = confusion_matrix(
    y_test,
    y_pred
)

print(cm)
# STEP 4
# Classification Report

from sklearn.metrics import classification_report

print(
    classification_report(
        y_test,
        y_pred
    )
)
model.save("skin_cancer_model.keras")

print("Model saved successfully!")