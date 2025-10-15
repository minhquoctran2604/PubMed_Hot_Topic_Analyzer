import pandas as pd
import json
import os

def create_normalized_csv_files(input_json_path, output_dir):
    """
    Processes a JSON file of PubMed articles to create a set of normalized CSV files
    suitable for building a Heterogeneous Information Network (HIN).

    This function creates unique, prefixed IDs for authors, journals, and keywords,
    and uses these IDs to define relationships in separate CSV files.
    """
    # --- 1. Setup and Load Data ---
    print(f"Loading data from {input_json_path}...")
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created output directory: {output_dir}")

    try:
        with open(input_json_path, 'r', encoding='utf-8') as f:
            articles = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error loading JSON file: {e}")
        return

    print(f"Successfully loaded {len(articles)} articles.")

    # --- 2. Initialize Data Structures for Normalization ---
    
    # Mappings from name to ID
    author_to_id = {}
    journal_to_id = {}
    keyword_to_id = {}

    # ID counters
    next_author_id = 1
    next_journal_id = 1
    next_keyword_id = 1

    # Data holders for final CSVs
    papers_data = []
    paper_author_relations = []
    paper_keyword_relations = []
    citation_relations = []

    # --- 3. Process Each Article in a Single Pass ---
    print("Processing articles to create normalized entities and relations...")
    for article in articles:
        paper_id = article.get('pubmed_id')
        if not paper_id:
            continue

        # --- Process Journal ---
        journal_name = article.get('journal')
        journal_id = None
        if journal_name:
            if journal_name not in journal_to_id:
                journal_id = f"j{next_journal_id}"
                journal_to_id[journal_name] = journal_id
                next_journal_id += 1
            else:
                journal_id = journal_to_id[journal_name]

        # --- Add Paper Record ---
        papers_data.append({
            'paper_id': paper_id,
            'title': article.get('title', ''),
            'publication_date': article.get('publication_date', ''),
            'journal_id': journal_id,
            'abstract': article.get('abstract', '') 
        })

        # --- Process Authors ---
        authors = article.get('authors', [])
        for author_name in authors:
            if author_name not in author_to_id:
                author_id = f"a{next_author_id}"
                author_to_id[author_name] = author_id
                next_author_id += 1
            else:
                author_id = author_to_id[author_name]
            paper_author_relations.append({'paper_id': paper_id, 'author_id': author_id})

        # --- Process Keywords (MeSH Terms) ---
        keywords = article.get('mesh_terms', [])
        for keyword_text in keywords:
            if keyword_text not in keyword_to_id:
                keyword_id = f"k{next_keyword_id}"
                keyword_to_id[keyword_text] = keyword_id
                next_keyword_id += 1
            else:
                keyword_id = keyword_to_id[keyword_text]
            paper_keyword_relations.append({'paper_id': paper_id, 'keyword_id': keyword_id})

        # --- Process Citations ---
        references = article.get('citations', {}).get('references', [])
        for ref_id in references:
            citation_relations.append({'citing_paper_id': paper_id, 'cited_paper_id': ref_id})

    print("Finished processing. Now creating normalized CSV files...")

    # --- 4. Create and Save DataFrames ---

    # Node Files
    df_papers = pd.DataFrame(papers_data)
    df_papers.to_csv(os.path.join(output_dir, 'papers.csv'), index=False)
    print(f"-> Saved papers.csv with {len(df_papers)} records.")

    # Invert mappings to create entity files
    authors_data = [{'author_id': v, 'author_name': k} for k, v in author_to_id.items()]
    df_authors = pd.DataFrame(authors_data)
    df_authors.to_csv(os.path.join(output_dir, 'authors.csv'), index=False)
    print(f"-> Saved authors.csv with {len(df_authors)} unique authors.")

    journals_data = [{'journal_id': v, 'journal_name': k} for k, v in journal_to_id.items()]
    df_journals = pd.DataFrame(journals_data)
    df_journals.to_csv(os.path.join(output_dir, 'journals.csv'), index=False)
    print(f"-> Saved journals.csv with {len(df_journals)} unique journals.")

    keywords_data = [{'keyword_id': v, 'keyword_text': k} for k, v in keyword_to_id.items()]
    df_keywords = pd.DataFrame(keywords_data)
    df_keywords.to_csv(os.path.join(output_dir, 'keywords.csv'), index=False)
    print(f"-> Saved keywords.csv with {len(df_keywords)} unique keywords.")

    # Edge Files
    df_paper_authors = pd.DataFrame(paper_author_relations)
    df_paper_authors.to_csv(os.path.join(output_dir, 'paper_authors.csv'), index=False)
    print(f"-> Saved paper_authors.csv with {len(df_paper_authors)} relations.")

    df_paper_keywords = pd.DataFrame(paper_keyword_relations)
    df_paper_keywords.to_csv(os.path.join(output_dir, 'paper_keywords.csv'), index=False)
    print(f"-> Saved paper_keywords.csv with {len(df_paper_keywords)} relations.")

    df_citations = pd.DataFrame(citation_relations)
    df_citations.to_csv(os.path.join(output_dir, 'citations.csv'), index=False)
    print(f"-> Saved citations.csv with {len(df_citations)} citation links.")
    
    print("\n🎉 All 7 normalized CSV files have been created successfully!")


if __name__ == "__main__":
    INPUT_JSON = 'articles.json'
    OUTPUT_DIRECTORY = 'hin_data'
    
    create_normalized_csv_files(INPUT_JSON, OUTPUT_DIRECTORY)