import spacy

# 1. Load a pre-trained English language model
# You might need to download it first: python -m spacy download en_core_web_sm
nlp = spacy.load("en_core_web_sm")

# 2. Process a sample text
text = "Apple is looking at buying U.K. startup for $1 billion. Tim Cook, the CEO, announced this in London."
doc = nlp(text)

# 3. Tokenization and Part-of-Speech Tagging
print("--- Tokens and POS Tags ---")
for token in doc:
    print(f"{token.text:<10} {token.pos_:<10} {token.dep_:<10}")

# 4. Named Entity Recognition (NER)
print("\n--- Named Entities ---")
for ent in doc.ents:
    print(f"{ent.text:<20} {ent.label_:<10}")

# 5. Sentence Segmentation
print("\n--- Sentences ---")
for sent in doc.sents:
    print(sent.text)

# 6. Rule-based Matching (example: finding "U.K. startup")
from spacy.matcher import Matcher

matcher = Matcher(nlp.vocab)
pattern = [{"TEXT": "U.K."}, {"TEXT": "startup"}]
matcher.add("UK_STARTUP", [pattern])

matches = matcher(doc)
print("\n--- Rule-based Matches ---")
for match_id, start, end in matches:
    span = doc[start:end]
    print(f"Found match: {span.text}")
