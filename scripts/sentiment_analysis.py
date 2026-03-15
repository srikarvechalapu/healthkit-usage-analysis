"""Apply NLTK VADER sentiment to developer forum thread titles."""

import os
import sys
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def ensure_nltk_data():
    """Download VADER lexicon if missing."""
    import nltk
    try:
        nltk.data.find("sentiment/vader_lexicon.zip")
    except LookupError:
        print("Downloading VADER lexicon...")
        nltk.download("vader_lexicon", quiet=True)


def classify_sentiment(compound):
    """Map compound score to positive/neutral/negative."""
    if compound >= 0.05:
        return "positive"
    elif compound <= -0.05:
        return "negative"
    else:
        return "neutral"


def main():
    ensure_nltk_data()
    from nltk.sentiment.vader import SentimentIntensityAnalyzer

    forum_path = os.path.join(DATA_DIR, "02_developer_forum_threads.csv")
    if not os.path.exists(forum_path):
        print(f"Error: {forum_path} not found.")
        sys.exit(1)

    df = pd.read_csv(forum_path)
    print(f"Loaded {len(df)} forum threads")

    print(f"\nBefore:")
    print(df["sentiment"].value_counts().to_string())

    # Run VADER
    sia = SentimentIntensityAnalyzer()
    sentiments = []
    compound_scores = []

    for _, row in df.iterrows():
        text = str(row.get("title", ""))
        scores = sia.polarity_scores(text)
        compound_scores.append(scores["compound"])
        sentiments.append(classify_sentiment(scores["compound"]))

    df["sentiment"] = sentiments
    df["sentiment_compound"] = compound_scores

    print(f"\nAfter:")
    print(df["sentiment"].value_counts().to_string())

    print(f"\nSamples:")
    for _, row in df.head(10).iterrows():
        print(f"  [{row['sentiment']:>8}] ({row['sentiment_compound']:+.3f}) {row['title'][:80]}")

    # Save (drop compound to keep schema consistent)
    df_out = df.drop(columns=["sentiment_compound"])
    df_out.to_csv(forum_path, index=False)
    print(f"\nUpdated: {forum_path}")

    # Rebuild unified CSV
    print("\nRebuilding unified dataset...")
    import subprocess
    scripts_dir = os.path.dirname(os.path.abspath(__file__))
    subprocess.run([sys.executable, os.path.join(scripts_dir, "create_unified_csv.py")])


if __name__ == "__main__":
    main()
