import cv2
import numpy as np
import tensorflow as tf

# Load the trained model
model = tf.keras.models.load_model("skin_cancer_model.keras")

# Load the test image
img = cv2.imread("test.jpg")

# Check if the image exists
if img is None:
    print("Image not found!")
    exit()

# Resize the image
img = cv2.resize(img, (28, 28))

# Normalize the image
img = img / 255.0

# Add one extra dimension
img = np.expand_dims(img, axis=0)

# Predict
prediction = model.predict(img)

predicted_class = np.argmax(prediction)

confidence = np.max(prediction) * 100
print("Confidence =", round(confidence, 2), "%")
# Class names
classes = [
    "akiec",
    "bcc",
    "bkl",
    "df",
    "mel",
    "nv",
    "vasc"
]

# Print the result
print("Predicted Class =", predicted_class)
print("Prediction =", classes[predicted_class])