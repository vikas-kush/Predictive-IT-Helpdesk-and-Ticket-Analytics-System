import re
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

# Domain-specific filler words to remove alongside standard English stopwords
CUSTOM_STOPWORDS = set(ENGLISH_STOP_WORDS).union(
    {"please", "help", "thanks", "thank", "hi", "hello", "issue", "problem", "need", "getting"}
)


def clean_text(text: str) -> str:
    """Normalize ticket text: lowercase, strip URLs/punctuation/digits, remove stopwords."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"http\S+|www\.\S+", " ", text)        # Remove URLs
    text = re.sub(r"[^a-z\s]", " ", text)                 # Keep alphabetic characters only
    tokens = [
        tok for tok in text.split()
        if tok not in CUSTOM_STOPWORDS and len(tok) > 2
    ]
    return " ".join(tokens)


def combine_ticket_text(title: str, description: str) -> str:
    """Weight title twice so key summary terms carry stronger TF-IDF signal."""
    clean_title = clean_text(title)
    clean_desc = clean_text(description)
    return f"{clean_title} {clean_title} {clean_desc}".strip()


def create_tfidf_vectorizer(max_features: int = 1500) -> TfidfVectorizer:
    """Return a configured TF-IDF vectorizer with unigrams + bigrams."""
    return TfidfVectorizer(
        max_features=max_features,
        ngram_range=(1, 2),
        sublinear_tf=True,
    )
