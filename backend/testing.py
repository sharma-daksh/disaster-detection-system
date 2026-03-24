from transformers import DistilBertForSequenceClassification, DistilBertTokenizerFast, pipeline

# Load model + tokenizer from the saved folder
model = DistilBertForSequenceClassification.from_pretrained("./distilbert-disaster")
tokenizer = DistilBertTokenizerFast.from_pretrained("./distilbert-disaster")

# Create a pipeline for inference
classifier = pipeline("text-classification", model=model, tokenizer=tokenizer)

# Example usage
text = "After severely  #disaster raise your hand, step out and take positive initiative to help out flash floods victim people in #Buner #Swat   "
print(classifier(text))
