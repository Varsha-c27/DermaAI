import pandas as pd

df = pd.read_csv("Dataset/HAM10000_metadata.csv")

print("Total images:", len(df))

print("\nClass distribution:")
print(df["dx"].value_counts())

print("\nMissing values:")
print(df.isnull().sum())