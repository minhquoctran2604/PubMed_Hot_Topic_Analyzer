import networkx as nx
import pandas as pd
import os
import pickle

def build_hin_from_csv(data_dir):
    print(f"Starting to build HIN from data in '{data_dir}'...")

    if not os.path.exists(data_dir):
        print(f"Error: Data directory '{data_dir}' not found.")
        return None

    # --- 1. Initialize an empty Graph ---
    G = nx.Graph()
    print("Initialized an empty NetworkX graph.")

    # --- 2. Add Nodes from Entity Files ---
    # A helper dictionary to map filenames to node types and ID columns
    node_files = {
        'papers.csv': {'type': 'Paper', 'id_col': 'paper_id'},
        'authors.csv': {'type': 'Author', 'id_col': 'author_id'},
        'journals.csv': {'type': 'Journal', 'id_col': 'journal_id'},
        'keywords_cleaned.csv': {'type': 'Keyword', 'id_col': 'keyword_id'}
    }

    for filename, info in node_files.items():
        file_path = os.path.join(data_dir, filename)
        try:
            # Force the ID column to be read as a string to ensure consistency
            df = pd.read_csv(file_path, dtype={info['id_col']: str})
            # Add each row as a node with its data as attributes
            for index, row in df.iterrows():
                node_id = row[info['id_col']]
                # Convert row to a dictionary of attributes
                attributes = row.to_dict()
                # Add the 'type' attribute
                attributes['type'] = info['type']
                G.add_node(node_id, **attributes)
            print(f"-> Added {len(df)} nodes of type '{info['type']}' from '{filename}'.")
        except FileNotFoundError:
            print(f"Warning: Node file '{file_path}' not found. Skipping.")
        except Exception as e:
            print(f"An error occurred while processing {filename}: {e}")

    # --- 3. Add Edges from Relation Files ---
    # A helper dictionary to map filenames to edge types and column names
    edge_files = {
        'paper_authors.csv': {'u': 'paper_id', 'v': 'author_id', 'type': 'writes'},
        'paper_keywords_cleaned.csv': {'u': 'paper_id', 'v': 'keyword_id', 'type': 'has_keyword'},
        'citations.csv': {'u': 'citing_paper_id', 'v': 'cited_paper_id', 'type': 'cites'},
        # We can derive 'published_in' from the papers.csv itself
    }
    
    # Add edges from relation files
    for filename, info in edge_files.items():
        file_path = os.path.join(data_dir, filename)
        try:
            # Force ID columns to be read as strings
            df = pd.read_csv(file_path, dtype={info['u']: str, info['v']: str})
            for index, row in df.iterrows():
                u, v = row[info['u']], row[info['v']]
                # Ensure both nodes exist before adding an edge
                if G.has_node(u) and G.has_node(v):
                    G.add_edge(u, v, type=info['type'])
                else:
                    # This can happen if the cited paper is not in our dataset
                    if info['type'] == 'cites' and not G.has_node(v):
                        # Optionally add the cited paper as a node with minimal info
                        G.add_node(v, type='Paper', title='External Citation')
                        G.add_edge(u, v, type=info['type'])
                    # else:
                        # print(f"Skipping edge ({u}, {v}) because one or both nodes do not exist.")

            print(f"-> Added {G.number_of_edges()} edges of type '{info['type']}' from '{filename}'.")
        except FileNotFoundError:
            print(f"Warning: Edge file '{file_path}' not found. Skipping.")
        except Exception as e:
            print(f"An error occurred while processing {filename}: {e}")

    # Add 'published_in' edges derived from papers.csv
    try:
        papers_df = pd.read_csv(os.path.join(data_dir, 'papers.csv'), dtype={'paper_id': str, 'journal_id': str})
        papers_df.dropna(subset=['paper_id', 'journal_id'], inplace=True)
        for index, row in papers_df.iterrows():
            paper_id, journal_id = row['paper_id'], row['journal_id']
            if G.has_node(paper_id) and G.has_node(journal_id):
                G.add_edge(paper_id, journal_id, type='published_in')
        print(f"-> Added {len(papers_df)} 'published_in' edges derived from 'papers.csv'.")
    except FileNotFoundError:
        print("Warning: 'papers.csv' not found, cannot add 'published_in' edges.")
    except Exception as e:
        print(f"An error occurred while creating 'published_in' edges: {e}")


    print("\n--- HIN Construction Summary ---")
    print(f"Total nodes: {G.number_of_nodes()}")
    print(f"Total edges: {G.number_of_edges()}")
    print("---------------------------------")
    
    return G

if __name__ == '__main__':
    # Define the directory where the CSV files are located
    HIN_DATA_DIR = 'hin_data'
    
    # Build the HIN
    hin_graph = build_hin_from_csv(HIN_DATA_DIR)
    
    if hin_graph:
        print("\n🎉 HIN graph built successfully!")
        
        # Save the graph to a file
        output_filename = 'hin_graph.gpickle'
        print(f"Saving graph to {output_filename}...")
        with open(output_filename, 'wb') as f:
            pickle.dump(hin_graph, f)
        print("Graph saved successfully.")

        sample_paper_node = '40642109' # Example paper ID from your description
        if hin_graph.has_node(sample_paper_node):
            print(f"\nInspecting sample node '{sample_paper_node}':")
            print(hin_graph.nodes[sample_paper_node])
            print("\nNeighbors of the sample node:")
            for neighbor in hin_graph.neighbors(sample_paper_node):
                edge_data = hin_graph.get_edge_data(sample_paper_node, neighbor)
                neighbor_type = hin_graph.nodes[neighbor]['type']
                print(f"  - ({neighbor_type}) {neighbor}, via edge type: '{edge_data['type']}'")

    else:
        print("\nFailed to build HIN graph.")
