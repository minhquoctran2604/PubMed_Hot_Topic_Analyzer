import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
import re

def build_stopwords(papers_csv_path, output_stopwords_path, idf_quantile=0.01):
    
    print("Building comprehensive stop word list...")
    # 2. Identify Domain-Specific Stop Words
    try:
        papers_df = pd.read_csv(papers_csv_path)
    except FileNotFoundError:
        print(f"Error: {papers_csv_path} not found. Please ensure the file exists.")
        return

    
    if 'abstract' not in papers_df.columns:
        print("Warning: 'abstract' column not found in papers.csv. Using 'title' only.")
        papers_df['abstract'] = '' # Add an empty abstract column if it doesn't exist

    papers_df['text'] = papers_df['title'].fillna('') + ' ' + papers_df['abstract'].fillna('')
    documents = papers_df['text'].tolist()

    # Apply TF-IDF. TfidfVectorizer will handle lowercasing and use its built-in 'english' stop words.
    tfidf_vectorizer = TfidfVectorizer(stop_words='english', max_df=0.9)
    tfidf_matrix = tfidf_vectorizer.fit_transform(documents)
    feature_names = tfidf_vectorizer.get_feature_names_out()
    idf_scores = tfidf_vectorizer.idf_

    # Create a DataFrame for IDF scores
    idf_df = pd.DataFrame({'word': feature_names, 'idf': idf_scores})

    # Identify words with very low IDF scores (highly frequent across documents)
    # These are candidates for domain-specific stopwords, using a quantile-based threshold
    threshold_value = idf_df['idf'].quantile(idf_quantile)
    domain_specific_stopwords = set(idf_df[idf_df['idf'] < threshold_value]['word'])
    print(f"Identified domain-specific stopwords count (IDF < {threshold_value:.4f} (quantile {idf_quantile*100}%)): {len(domain_specific_stopwords)}")
    print("Sample domain-specific stopwords:", list(domain_specific_stopwords)[:20]) # Print a sample

    # 3. Merge and "Enrich" the Stop Word Set
    # Get the stop words used by TfidfVectorizer
    builtin_english_stopwords = set(tfidf_vectorizer.get_stop_words())
    final_stopwords = builtin_english_stopwords.union(domain_specific_stopwords)
    print(f"Total final stopwords count: {len(final_stopwords)}")

    # Save the final stop words to a file
    with open(output_stopwords_path, 'w', encoding='utf-8') as f:
        for word in sorted(list(final_stopwords)):
            f.write(word + '\n')

    print(f"Stop words saved to {output_stopwords_path}")

if __name__ == "__main__":
    papers_csv_path = "D:/Document/Research/hin_data/papers.csv"
    output_stopwords_path = "D:/Document/Research/stopwords.txt"
    build_stopwords(papers_csv_path, output_stopwords_path)
