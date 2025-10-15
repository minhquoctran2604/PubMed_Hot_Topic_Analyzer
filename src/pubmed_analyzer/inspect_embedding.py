import warnings
from gensim.models import KeyedVectors

# Tắt các cảnh báo không cần thiết từ gensim
warnings.filterwarnings("ignore", category=UserWarning, module='gensim')

def inspect_model_vocabulary(model_path):
    """
    Loads the model and displays a part of its vocabulary (the keywords).
    """
    try:
        # Load the model from the .bin file
        print(f"--- Opening and reading file '{model_path}'... ---")
        model = KeyedVectors.load_word2vec_format(model_path, binary=True)
        print("--- File read successfully! ---")

        # Get the list of all keywords in the model
        vocabulary = model.index_to_key
        
        print(f"\n>>> TOTAL KEYWORDS FOUND IN FILE: {len(vocabulary)}")
        
        # Print the first 30 keywords as proof
        print("\n>>> HERE ARE THE FIRST 30 KEYWORDS FOUND INSIDE THE FILE:")
        for i, word in enumerate(vocabulary[:30]):
            print(f"{i+1}. {word}")

    except FileNotFoundError:
        print(f"ERROR: Model file not found at '{model_path}'.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    MODEL_FILE = "node_embeddings.bin"
    inspect_model_vocabulary(MODEL_FILE)
