import spacy
from spacy.training.example import Example
from spacy.util import minibatch, compounding
import random

# Define your annotated training data here (example below)
TRAIN_DATA = [
    (
        "John Doe experienced software engineer based in New York. Email: john.doe@example.com",
        {"entities": [(0, 8, "NAME"), (39, 47, "LOCATION"), (55, 74, "EMAIL")]}
    ),
    (
        "Jane Smith holds a B.Tech degree from IIT Delhi and has skills in Python and React.",
        {"entities": [(0, 10, "NAME"), (29, 34, "DEGREE"), (45, 54, "INSTITUTION"), (82, 88, "SKILL"), (93, 98, "SKILL")]}
    ),
    # Add more annotated examples here...
]

# Load blank English model
nlp = spacy.blank("en")

# Add NER pipeline to the model
ner = nlp.add_pipe("ner")

# Add custom labels
labels = ["NAME", "EMAIL", "PHONE", "LOCATION", "SKILL", "DEGREE", "INSTITUTION", "COMPANY", "JOB_TITLE"]
for label in labels:
    ner.add_label(label)

# Disable other pipelines during training
other_pipes = [pipe for pipe in nlp.pipe_names if pipe != "ner"]

with nlp.disable_pipes(*other_pipes):
    optimizer = nlp.begin_training()
    for itn in range(30):  # Number of iterations
        random.shuffle(TRAIN_DATA)
        losses = {}
        batches = minibatch(TRAIN_DATA, size=compounding(4.0, 32.0, 1.001))
        for batch in batches:
            examples = []
            for text, annotation in batch:
                doc = nlp.make_doc(text)
                example = Example.from_dict(doc, annotation)
                examples.append(example)
            nlp.update(examples, sgd=optimizer, drop=0.35, losses=losses)
        print(f"Iteration {itn + 1}, Losses: {losses}")

# Save the trained model to disk
nlp.to_disk("resume_ner_model")
print("Model saved to 'resume_ner_model' folder")
