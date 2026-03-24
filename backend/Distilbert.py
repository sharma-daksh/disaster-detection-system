# DistilBERT Disaster Classification - Full Script

import torch
import pandas as pd
from datasets import Dataset, DatasetDict
from transformers import (
    DistilBertTokenizerFast,
    DistilBertForSequenceClassification,
    Trainer,
    TrainingArguments
)
import numpy as np
import evaluate

# -----------------------------
# Step 1: Check GPU
# -----------------------------
device = "cuda" if torch.cuda.is_available() else "cpu"
print("CUDA available:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))

# -----------------------------
# Step 2: Load Dataset
# -----------------------------
df = pd.read_csv("tweets.csv")  # replace with your dataset path
print("Columns:", df.columns.tolist())
print(df.head(3))

# Keep only required columns
df = df[["text", "target"]].rename(columns={"target": "label"})

# Show class distribution
print("Class counts:\n", df["label"].value_counts())

# -----------------------------
# Step 3: Train/Validation Split
# -----------------------------
train_df = df.sample(frac=0.8, random_state=42)
valid_df = df.drop(train_df.index)

# Convert to Hugging Face Dataset
dataset = DatasetDict({
    "train": Dataset.from_pandas(train_df.reset_index(drop=True)),
    "validation": Dataset.from_pandas(valid_df.reset_index(drop=True))
})

# -----------------------------
# Step 4: Load Tokenizer
# -----------------------------
tokenizer = DistilBertTokenizerFast.from_pretrained("distilbert-base-uncased")

def preprocess(examples):
    return tokenizer(examples["text"], truncation=True, padding="max_length", max_length=128)

dataset = dataset.map(preprocess, batched=True)

# -----------------------------
# Step 5: Load Model
# -----------------------------
model = DistilBertForSequenceClassification.from_pretrained(
    "distilbert-base-uncased",
    num_labels=2
).to(device)

# -----------------------------
# Step 6: Define Metrics
# -----------------------------
accuracy = evaluate.load("accuracy")
f1 = evaluate.load("f1")

def compute_metrics(eval_pred):
    logits, labels = eval_pred
    predictions = np.argmax(logits, axis=-1)
    acc = accuracy.compute(predictions=predictions, references=labels)
    f1_score = f1.compute(predictions=predictions, references=labels, average="weighted")
    return {"accuracy": acc["accuracy"], "f1": f1_score["f1"]}

# -----------------------------
# Step 7: Training Arguments
# -----------------------------
training_args = TrainingArguments(
    output_dir="./results",
    eval_strategy="epoch",
    save_strategy="epoch",
    learning_rate=2e-5,
    per_device_train_batch_size=16,
    per_device_eval_batch_size=16,
    num_train_epochs=3,
    weight_decay=0.01,
    logging_dir="./logs",
    logging_steps=10,
    load_best_model_at_end=True,
    metric_for_best_model="f1",
    greater_is_better=True,
)


# -----------------------------
# Step 8: Initialize Trainer
# -----------------------------
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=dataset["train"],
    eval_dataset=dataset["validation"],
    tokenizer=tokenizer,
    compute_metrics=compute_metrics
)

# -----------------------------
# Step 9: Train Model
# -----------------------------
trainer.train()

# -----------------------------
# Step 10: Evaluate
# -----------------------------
results = trainer.evaluate()
print("Final Evaluation:", results)

# -----------------------------
# Step 11: Save Model
# -----------------------------
trainer.save_model("./distilbert-disaster")
tokenizer.save_pretrained("./distilbert-disaster")

# -----------------------------
# Step 12: Custom Test
# -----------------------------
test_text = "Flood in Mumbai has caused massive damage."
inputs = tokenizer(test_text, return_tensors="pt").to(device)
outputs = model(**inputs)
pred = outputs.logits.argmax(dim=-1).item()

if pred == 1:
    print("🚨 Disaster-related")
else:
    print("✅ Not disaster-related")
