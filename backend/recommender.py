import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from db_config import get_connection

def load_data():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM tools", conn)
    conn.close()
    return df

def get_popularity():
    conn = get_connection()
    pop_df = pd.read_sql("""
        SELECT tool_name, COUNT(*) as count
        FROM history
        GROUP BY tool_name
    """, conn)
    conn.close()
    return pop_df

def recommend_tools(profession, task, skill, budget):

    df = load_data()

    # STEP 1: Filter by skill first
    df = df[df["skill"].str.lower() == skill.lower()]

    # STEP 2: Filter by budget
    if budget.lower() == "free":
        df = df[
            (df["pricing"].str.lower() == "free") |
            (df["pricing"].str.lower() == "freemium")
        ]

    # If too few tools after filtering, fallback to full dataset
    if len(df) < 5:
        df = load_data()

    # STEP 3: Combine important columns
    df["combined"] = (
        df["profession"] + " " +
        df["tasks"] + " " +
        df["category"]
    )

    # TF-IDF
    vectorizer = TfidfVectorizer(stop_words="english")
    vectors = vectorizer.fit_transform(df["combined"])

    user_input = profession + " " + task
    user_vector = vectorizer.transform([user_input])

    similarity_scores = cosine_similarity(user_vector, vectors).flatten()
    df["similarity"] = similarity_scores

    # Merge popularity
    popularity = get_popularity()
    df = df.merge(popularity, left_on="name", right_on="tool_name", how="left")
    df["count"] = df["count"].fillna(0)

    # Normalize popularity
    if df["count"].max() != 0:
        df["count"] = df["count"] / df["count"].max()

    # Normalize rating
    df["rating_norm"] = df["rating"] / 5

    # FINAL HYBRID SCORE
    df["final_score"] = (
        0.7 * df["similarity"] +
        0.15 * df["count"] +
        0.15 * df["rating_norm"]
    )

    return df.sort_values("final_score", ascending=False).head(3)