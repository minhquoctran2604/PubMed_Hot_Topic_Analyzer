import networkx as nx
import random
from gensim.models import Word2Vec
import pickle

# Constants
WALK_LENGTH = 100
NUM_WALKS = 20
EMBEDDING_DIM = 128
WINDOW_SIZE = 5
NUM_WORKERS = 8
OUTPUT_EMBEDDINGS_FILE = 'node_embeddings.bin'
HIN_GRAPH_FILE = 'hin_graph.gpickle'

def load_hin_graph(file_path):
    """Loads the HIN graph from a gpickle file."""
    print(f"Loading HIN graph from {file_path}...")
    with open(file_path, 'rb') as f:
        G = pickle.load(f)
    print("Graph loaded successfully.")
    print(f"Graph has {G.number_of_nodes()} nodes and {G.number_of_edges()} edges.")
    return G

def metapath_random_walk(G, start_node, metapath, walk_length):
    
    walk = [start_node]
    current_node = start_node
    # Start at the first position in the metapath
    current_metapath_pos = 0
    
    for i in range(walk_length - 1):
        # Determine the next type of node to walk to based on the metapath
        next_metapath_pos = (current_metapath_pos + 1) % len(metapath)
        next_node_type = metapath[next_metapath_pos]
        
        # Get neighbors of the correct type
        neighbors = [n for n in G.neighbors(current_node) if G.nodes[n]['type'] == next_node_type]
        
        if not neighbors:
            break
            
        # Move to the next node
        current_node = random.choice(neighbors)
        walk.append(current_node)
        
        # Update our position in the metapath
        current_metapath_pos = next_metapath_pos
        
    return walk

def generate_walks(G, metapaths, num_walks, walk_length):
    """Generates metapath-guided random walks for all nodes of starting types in metapaths."""
    walks = []
    # Get all unique starting node types from the defined metapaths
    start_node_types = set(mp[0] for mp in metapaths)
    
    print(f"Generating walks starting from node types: {list(start_node_types)}")

    for i in range(num_walks):
        # In each iteration, generate walks for all relevant nodes
        for start_type in start_node_types:
            nodes_of_type = [n for n, attr in G.nodes(data=True) if attr.get('type') == start_type]
            if not nodes_of_type:
                print(f"Warning: No nodes of type '{start_type}' found to start walks.")
                continue
            
            print(f"  (Walk {i+1}/{num_walks}) Generating walks for {len(nodes_of_type)} '{start_type}' nodes...")
            random.shuffle(nodes_of_type)
            
            for node in nodes_of_type:
                # Find all metapaths that start with this node's type
                relevant_metapaths = [mp for mp in metapaths if mp[0] == start_type]
                if not relevant_metapaths:
                    continue

                # Choose a random metapath from the relevant ones
                chosen_metapath = random.choice(relevant_metapaths)
                
                walk = metapath_random_walk(G, node, chosen_metapath, walk_length)
                if len(walk) > 1: # Only add non-trivial walks
                    walks.append(walk)
            
    print(f"\nGenerated a total of {len(walks)} non-trivial walks.")
    # Add debugging for walk lengths
    if walks:
        print("Sample of first 10 walk lengths:", [len(w) for w in walks[:10]])
        print("Sample of last 10 walk lengths:", [len(w) for w in walks[-10:]])

    return walks

def main():
    G = load_hin_graph(HIN_GRAPH_FILE)
    
    # 1. Define metapaths using capitalized types to match the graph
    metapaths = [
        # Existing paths
        ['Paper', 'Author', 'Paper'],        # P-A-P: Co-authorship
        ['Paper', 'Journal', 'Paper'],       # P-J-P: Papers in the same journal
        ['Paper', 'Keyword', 'Paper'],       # P-K-P: Papers with the same keyword
        # New paths utilizing citations for deeper context
        ['Author', 'Paper', 'Paper', 'Author'],    # A-P-P-A: Authors linked by citation
        ['Keyword', 'Paper', 'Paper', 'Keyword'],  # K-P-P-K: Keywords linked by citation
    ]
    
    # 2. Generate metapath-guided random walks
    walks = generate_walks(G, metapaths, NUM_WALKS, WALK_LENGTH)

    # Sanity check for generated walks
    if not walks or not any(walks):
        print("\nError: No valid walks were generated.")
        print("The 'walks' list is empty or contains only empty walks.")
        print("This is likely because the graph is structured in a way that prevents the metapath-guided walks from proceeding.")
        print("For example, a 'Paper' node might be missing a link to an 'Author' or 'Keyword', causing the walk to terminate immediately.")
        print("Please inspect your data generation and graph construction steps.")
        return  # Exit gracefully

    # Ensure all node IDs in walks are strings, as required by Word2Vec
    walks = [[str(node) for node in walk] for walk in walks]
    
    # 3. Train Word2Vec model
    print("\nTraining Word2Vec model...")
    model = Word2Vec(
        sentences=walks,
        vector_size=EMBEDDING_DIM,
        window=WINDOW_SIZE,
        min_count=1,
        sg=1,  # Use Skip-Gram
        workers=NUM_WORKERS,
        hs=0, # Use Negative Sampling
        negative=5 # Number of negative samples
    )
    print("Model training complete.")

    # 4. Save embeddings
    print(f"Saving node embeddings to {OUTPUT_EMBEDDINGS_FILE}...")
    model.wv.save_word2vec_format(OUTPUT_EMBEDDINGS_FILE, binary=True)
    print("Embeddings saved successfully.")

if __name__ == '__main__':
    main()
