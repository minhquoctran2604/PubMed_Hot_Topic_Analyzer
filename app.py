import streamlit as st
import pandas as pd
import json
import os
import re

# --- Configuration ---
DATA_DIR = "hin_data"
HOTNESS_SCORES_PATH = "hotness_scores.json"


# --- Helper Functions ---
def normalize_text(text):
    """Converts to lowercase, removes punctuation, and strips whitespace."""
    if not isinstance(text, str):
        return ""
    return re.sub(r"[^\w\s]", "", text).lower().strip()


# --- Caching Functions ---
@st.cache_data
def load_data(data_dir):
    """Loads papers, keywords, and the paper-keyword relationships."""
    try:
        papers_df = pd.read_csv(
            os.path.join(data_dir, "papers.csv"), dtype={"paper_id": str}
        )
        keywords_df = pd.read_csv(
            os.path.join(data_dir, "keywords_cleaned.csv"), dtype={"keyword_id": str}
        )
        paper_keywords_df = pd.read_csv(
            os.path.join(data_dir, "paper_keywords_cleaned.csv"),
            dtype={"paper_id": str, "keyword_id": str},
        )

        # Create mappings for easy lookup
        paper_id_to_name = {
            row["paper_id"]: row["title"] for _, row in papers_df.iterrows()
        }
        normalized_name_to_id = {
            normalize_text(row["title"]): row["paper_id"]
            for _, row in papers_df.iterrows()
        }
        keyword_id_to_text = {
            row["keyword_id"]: row["keyword_text"] for _, row in keywords_df.iterrows()
        }

        return {
            "paper_keywords": paper_keywords_df,
            "normalized_name_to_id": normalized_name_to_id,
            "paper_id_to_name": paper_id_to_name,
            "keyword_id_to_text": keyword_id_to_text,
        }
    except FileNotFoundError as e:
        st.error(f"Data file not found: {e.filename}")
        return None


@st.cache_data
def load_hotness_scores(path):
    """Loads the pre-calculated hotness scores."""
    try:
        with open(path, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        st.error(f"Hotness scores file not found: {path}")
        return None


# --- Main Application Logic ---
st.set_page_config(page_title="Hot Topic Analyzer", layout="wide")
st.title("🔥 Hot Topic Analyzer for Scientific Papers")
st.write(
    "Select a paper to see its keywords ranked by their 'hotness' score, "
    "indicating current research trends."
)

# --- Load data ---
data = load_data(DATA_DIR)
hotness_scores = load_hotness_scores(HOTNESS_SCORES_PATH)

if not all([data, hotness_scores]):
    st.error("Application cannot start because one or more essential files are missing. Please check the error messages above.")
else:
    st.success("Data and hotness scores loaded successfully!")

    # --- User Interface ---
    normalized_name_to_id = data["normalized_name_to_id"]
    paper_id_to_name = data["paper_id_to_name"]

    selected_paper_input = st.text_input(
        "**1. Enter a paper title or ID:**",
        placeholder="e.g., 'The Evolving Landscape of...' OR '32133238'",
        key="paper_selector",
    ).strip()

    if st.button("Analyze Hot Topics", key="analyze_button"):
        if selected_paper_input:
            paper_id = None
            # First, check if the input is a raw ID that exists.
            if selected_paper_input in paper_id_to_name:
                paper_id = selected_paper_input
            else:
                # If not an ID, assume it's a name. Normalize it and look it up.
                normalized_input = normalize_text(selected_paper_input)
                paper_id = normalized_name_to_id.get(normalized_input)

            paper_title = paper_id_to_name.get(paper_id)

            # --- DEBUGGING BLOCK ---
            with st.expander("Debugging Info"):
                st.write("**Input String:**", selected_paper_input)
                st.write("**Found Paper ID:**", f"`{paper_id}`" if paper_id else "None")
                st.write("**Found Paper Title:**", f"`{paper_title}`" if paper_title else "None")

                # Dynamic check based on the actual found paper_id
                normalized_input = normalize_text(selected_paper_input)
                st.write("**Normalized Input:**", f"`{normalized_input}`")

                # Check against the title of the paper that was actually found
                normalized_title_from_db = normalize_text(paper_title) if paper_title else ""
                st.write("**Normalized Title from DB:**", f"`{normalized_title_from_db}`")

                # This comparison is most useful when the user enters a title, not an ID.
                st.write(
                    "**Does normalized input match normalized title from DB?**",
                    normalized_input == normalized_title_from_db,
                )
            # --- END DEBUGGING BLOCK ---

            if not paper_title:
                st.warning(
                    f"Could not find a paper with the identifier: '{selected_paper_input}'"
                )
            else:
                st.subheader(f"Analysis for: '{paper_title}'")

                # 1. Find all keyword_ids for the given paper_id
                paper_keywords_df = data["paper_keywords"]
                keyword_ids_for_paper = paper_keywords_df[
                    paper_keywords_df["paper_id"] == paper_id
                ]["keyword_id"]

                if keyword_ids_for_paper.empty:
                    st.info("This paper has no associated keywords in the dataset.")
                else:
                    # 2. Get keyword text and hotness score for each keyword
                    keyword_id_to_text = data["keyword_id_to_text"]
                    results = []
                    for kw_id in keyword_ids_for_paper:
                        kw_text = keyword_id_to_text.get(kw_id)
                        if kw_text:
                            # The hotness scores are keyed by the keyword text
                            score_info = hotness_scores.get(
                                kw_text, {"score": 0, "trend": "flat"}
                            )
                            results.append(
                                {
                                    "Keyword": kw_text,
                                    "Hotness Score": score_info.get("score", 0),
                                    "Trend": score_info.get("trend", "N/A"),
                                }
                            )

                    if not results:
                        st.info("Could not find hotness scores for the keywords of this paper.")
                    else:
                        # 3. Display results in a sorted DataFrame
                        results_df = pd.DataFrame(results)
                        results_df = results_df.sort_values(
                            by="Hotness Score", ascending=False
                        ).reset_index(drop=True)
                        st.dataframe(results_df, use_container_width=True)

        else:
            st.warning("Please enter a paper title or ID to analyze.")