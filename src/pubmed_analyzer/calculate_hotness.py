import networkx as nx
import pandas as pd
import pickle
import json
from datetime import datetime

# --- Constants ---
HIN_GRAPH_FILE = 'hin_graph.gpickle'
PAPERS_CSV_FILE = 'hin_data/papers.csv'
OUTPUT_SCORES_FILE = 'hotness_scores.json'

# --- Configuration for Hotness Score Calculation ---
# Weights for combining different metrics
WEIGHT_PAGERANK = 0.4
WEIGHT_RECENCY = 0.3
WEIGHT_MOMENTUM = 0.3

# --- Helper Functions ---

def parse_date(date_str):
    """Parses various date formats from PubMed into datetime objects."""
    if not isinstance(date_str, str):
        return None
    # Try formats like '2023', '2023-Jun', '2023 Jun'
    for fmt in ('%Y', '%Y-%b', '%Y %b', '%Y %b %d', '%Y-%m-%d'):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None

def normalize_scores(scores_dict):
    """Normalizes a dictionary of scores to a 0-1 range."""
    if not scores_dict:
        return {}
    min_score = min(scores_dict.values())
    max_score = max(scores_dict.values())
    if max_score == min_score:
        return {k: 0.5 for k in scores_dict} # Avoid division by zero
    return {k: (v - min_score) / (max_score - min_score) for k, v in scores_dict.items()}

# --- Main Calculation Functions ---

def calculate_pagerank(G, keyword_nodes):
    """Calculates PageRank for all nodes and returns scores for keywords."""
    print("Calculating PageRank...")
    pagerank = nx.pagerank(G, alpha=0.85)
    keyword_pagerank = {node: pagerank.get(node, 0) for node in keyword_nodes}
    return normalize_scores(keyword_pagerank)

def calculate_recency(G, keyword_nodes, papers_df):
    """Calculates a recency score for each keyword based on the publication dates of associated papers."""
    print("Calculating Recency scores...")
    keyword_recency = {}
    current_year = datetime.now().year

    for keyword in keyword_nodes:
        associated_papers = [n for n in G.neighbors(keyword) if G.nodes[n].get('type') == 'Paper']
        if not associated_papers:
            continue

        total_score = 0
        for paper_id in associated_papers:
            paper_date_series = papers_df.loc[papers_df['paper_id'] == paper_id, 'publication_date']
            if not paper_date_series.empty:
                paper_date = paper_date_series.iloc[0]
                if pd.notna(paper_date):
                    # Score is higher for more recent papers
                    age = current_year - paper_date.year
                    total_score += 1 / (age + 1) # Add 1 to avoid division by zero for current year
        
        if associated_papers:
            keyword_recency[keyword] = total_score / len(associated_papers) # Average score

    return normalize_scores(keyword_recency)

def calculate_momentum(G, keyword_nodes, papers_df):
    """Calculates a momentum score based on the number of recent publications for a keyword."""
    print("Calculating Momentum scores...")
    keyword_momentum = {}
    one_year_ago = datetime.now().year - 1

    for keyword in keyword_nodes:
        associated_papers = [n for n in G.neighbors(keyword) if G.nodes[n].get('type') == 'Paper']
        if not associated_papers:
            continue

        recent_papers_count = 0
        for paper_id in associated_papers:
            paper_date_series = papers_df.loc[papers_df['paper_id'] == paper_id, 'publication_date']
            if not paper_date_series.empty:
                paper_date = paper_date_series.iloc[0]
                if pd.notna(paper_date) and paper_date.year >= one_year_ago:
                    recent_papers_count += 1
        
        keyword_momentum[keyword] = recent_papers_count

    return normalize_scores(keyword_momentum)

# --- Main Execution ---

def main():
    # 1. Load data
    print(f"Loading HIN graph from {HIN_GRAPH_FILE}...")
    with open(HIN_GRAPH_FILE, 'rb') as f:
        G = pickle.load(f)

    print(f"Loading papers data from {PAPERS_CSV_FILE}...")
    papers_df = pd.read_csv(PAPERS_CSV_FILE, dtype={'paper_id': str})
    papers_df['publication_date'] = papers_df['publication_date'].apply(parse_date)

    # 2. Identify keyword nodes
    keyword_nodes = [n for n, attr in G.nodes(data=True) if attr.get('type') == 'Keyword']
    if not keyword_nodes:
        print("Error: No keyword nodes found in the graph.")
        return

    # 3. Calculate individual metrics
    pagerank_scores = calculate_pagerank(G, keyword_nodes)
    recency_scores = calculate_recency(G, keyword_nodes, papers_df)
    momentum_scores = calculate_momentum(G, keyword_nodes, papers_df)

    # 4. Combine scores into a final Hotness Score
    print("Combining scores into a final Hotness Score...")
    final_scores = {}
    for keyword in keyword_nodes:
        pr_score = pagerank_scores.get(keyword, 0)
        rec_score = recency_scores.get(keyword, 0)
        mom_score = momentum_scores.get(keyword, 0)
        
        hotness_score = (
            WEIGHT_PAGERANK * pr_score +
            WEIGHT_RECENCY * rec_score +
            WEIGHT_MOMENTUM * mom_score
        )
        final_scores[keyword] = hotness_score

    # 5. Save the final scores to a file
    print(f"Saving final hotness scores to {OUTPUT_SCORES_FILE}...")
    with open(OUTPUT_SCORES_FILE, 'w') as f:
        json.dump(final_scores, f, indent=4)

    print("\nHotness score calculation complete!")
    print(f"Scores for {len(final_scores)} keywords have been saved.")

if __name__ == '__main__':
    main()
