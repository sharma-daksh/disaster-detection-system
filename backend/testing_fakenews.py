from transformers import DistilBertForSequenceClassification, DistilBertTokenizer, pipeline

# Load model and tokenizer (change path if different)
model_path = "./results_fakenews"  # same as your TrainingArguments output_dir
tokenizer = DistilBertTokenizer.from_pretrained(model_path)
model = DistilBertForSequenceClassification.from_pretrained(model_path)

# Create a pipeline for sentiment/fake-news classification
nlp = pipeline("text-classification", model=model, tokenizer=tokenizer)

# Example tweets to test
tweets = [
    "#WATCH | Uttarakhand | Search operations continue in the flash-flood affected Dharali village in Uttarkashi district. A cloud burst on 5th August induced flash floods in Dharali and Harsil, causing immense destruction.",
    "Communal violence in Bhainsa, Telangana. Stones were pelted on Muslims houses and some houses and vehicles were set ablaze…",
    "The government announced a new policy on healthcare today.",
]

# Run predictions
for tweet in tweets:
    result = nlp(tweet)[0]
    print(f"Tweet: {tweet}\nPrediction: {result['label']} (score: {result['score']:.4f})\n")

