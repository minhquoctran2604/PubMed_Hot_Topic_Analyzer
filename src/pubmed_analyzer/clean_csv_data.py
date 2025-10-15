import pandas as pd
import re

def clean_csv_data(stopwords_path, keywords_csv_path, paper_keywords_csv_path,
                output_keywords_cleaned_path, output_paper_keywords_cleaned_path):
    
    print("Cleaning CSV data...")

    # 1. Load the Stop Word Set
    try:
        with open(stopwords_path, 'r', encoding='utf-8') as f:
            stopwords = set(f.read().splitlines())
        print(f"Loaded {len(stopwords)} stopwords from {stopwords_path}")
    except FileNotFoundError:
        print(f"Error: {stopwords_path} not found. Please run build_stopwords.py first.")
        return

    # 2. Filter keywords.csv
    try:
        keywords_df = pd.read_csv(keywords_csv_path)
    except FileNotFoundError:
        print(f"Error: {keywords_csv_path} not found.")
        return

    # Normalize keyword_text for comparison (lowercase, remove non-alphabetic)
    keywords_df['normalized_keyword_text'] = keywords_df['keyword_text'].apply(lambda x: re.sub(r'[^a-zA-Z\s]', '', str(x)).lower())

    # Filter out rows where normalized_keyword_text is in the stopwords set
    keywords_cleaned_df = keywords_df[~keywords_df['normalized_keyword_text'].isin(stopwords)].copy()
    # Drop the temporary normalized column before saving
    keywords_cleaned_df = keywords_cleaned_df.drop(columns=['normalized_keyword_text'])

    keywords_cleaned_df.to_csv(output_keywords_cleaned_path, index=False)
    print(f"Cleaned keywords saved to {output_keywords_cleaned_path}. Original: {len(keywords_df)} rows, Cleaned: {len(keywords_cleaned_df)} rows.")

    # 3. Filter paper_keywords.csv
    try:
        paper_keywords_df = pd.read_csv(paper_keywords_csv_path)
    except FileNotFoundError:
        print(f"Error: {paper_keywords_csv_path} not found.")
        return

    # Get valid keyword_ids from the cleaned keywords DataFrame
    valid_keyword_ids = set(keywords_cleaned_df['keyword_id'])

    # Filter paper_keywords_df to keep only rows with valid keyword_ids
    paper_keywords_cleaned_df = paper_keywords_df[paper_keywords_df['keyword_id'].isin(valid_keyword_ids)].copy()

    paper_keywords_cleaned_df.to_csv(output_paper_keywords_cleaned_path, index=False)
    print(f"Cleaned paper_keywords saved to {output_paper_keywords_cleaned_path}. Original: {len(paper_keywords_df)} rows, Cleaned: {len(paper_keywords_cleaned_df)} rows.")

if __name__ == "__main__":
    stopwords_path = "D:/Document/Research/stopwords.txt"
    keywords_csv_path = "D:/Document/Research/hin_data/keywords.csv"
    paper_keywords_csv_path = "D:/Document/Research/hin_data/paper_keywords.csv"
    output_keywords_cleaned_path = "D:/Document/Research/hin_data/keywords_cleaned.csv"
    output_paper_keywords_cleaned_path = "D:/Document/Research/hin_data/paper_keywords_cleaned.csv"

    clean_csv_data(stopwords_path, keywords_csv_path, paper_keywords_csv_path,output_keywords_cleaned_path, output_paper_keywords_cleaned_path)
