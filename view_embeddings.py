"""
view_embeddings.py - Script to view and analyze embeddings stored in pickle files.

Usage:
    python view_embeddings.py --file path/to/embeddings.pkl
    python view_embeddings.py --file path/to/embeddings.pkl --stats
"""

import pickle
import argparse
import numpy as np
from pathlib import Path


def load_pickle_embeddings(file_path: str):
    """Load embeddings from a pickle file."""
    with open(file_path, 'rb') as f:
        data = pickle.load(f)
    return data


def display_embeddings_info(data):
    """Display basic information about embeddings."""
    print("=" * 60)
    print("EMBEDDINGS FILE INFORMATION")
    print("=" * 60)
    
    if isinstance(data, dict):
        print(f"Type: Dictionary with {len(data)} keys")
        print(f"Keys: {list(data.keys())[:5]}...")
        
        # Show first few items
        for i, (key, value) in enumerate(data.items()):
            if i >= 3:
                break
            print(f"\nKey: {key}")
            print(f"  Value type: {type(value)}")
            if isinstance(value, np.ndarray):
                print(f"  Shape: {value.shape}")
                print(f"  Dtype: {value.dtype}")
                print(f"  Sample values: {value[:5]}")
            else:
                print(f"  Value: {value}")
    
    elif isinstance(data, list):
        print(f"Type: List with {len(data)} items")
        if len(data) > 0:
            print(f"First item type: {type(data[0])}")
            if isinstance(data[0], np.ndarray):
                print(f"First item shape: {data[0].shape}")
                print(f"Sample embedding: {data[0][:5]}")
    
    elif isinstance(data, np.ndarray):
        print(f"Type: NumPy Array")
        print(f"Shape: {data.shape}")
        print(f"Dtype: {data.dtype}")
        print(f"Min value: {data.min()}")
        print(f"Max value: {data.max()}")
        print(f"Mean: {data.mean():.4f}")
        print(f"Std: {data.std():.4f}")
        print(f"\nFirst 10 values: {data[:10]}")
    
    else:
        print(f"Type: {type(data)}")
        print(f"Content: {data}")


def display_embedding_stats(data):
    """Display detailed statistics about embeddings."""
    print("\n" + "=" * 60)
    print("DETAILED STATISTICS")
    print("=" * 60)
    
    embeddings = None
    
    # Extract embeddings from different data structures
    if isinstance(data, dict):
        # Try to find numpy arrays in the dictionary
        for key, value in data.items():
            if isinstance(value, np.ndarray):
                embeddings = value
                print(f"Found embeddings in key: {key}")
                break
    elif isinstance(data, list) and len(data) > 0:
        if isinstance(data[0], np.ndarray):
            embeddings = np.array(data)
            print(f"Found embeddings in list")
    elif isinstance(data, np.ndarray):
        embeddings = data
        print(f"Found embeddings as numpy array")
    
    if embeddings is not None:
        print(f"\nEmbedding Statistics:")
        print(f"  Total embeddings: {embeddings.shape[0] if len(embeddings.shape) > 1 else 1}")
        print(f"  Dimension: {embeddings.shape[1] if len(embeddings.shape) > 1 else embeddings.shape[0]}")
        print(f"  Min: {embeddings.min():.6f}")
        print(f"  Max: {embeddings.max():.6f}")
        print(f"  Mean: {embeddings.mean():.6f}")
        print(f"  Std: {embeddings.std():.6f}")
        print(f"  Median: {np.median(embeddings):.6f}")
        
        # Show a few sample embeddings
        print(f"\nSample Embeddings (first 3):")
        for i in range(min(3, embeddings.shape[0] if len(embeddings.shape) > 1 else 1)):
            if len(embeddings.shape) > 1:
                print(f"  Embedding {i}: {embeddings[i][:10]}... (showing first 10 dims)")
            else:
                print(f"  Embedding: {embeddings[:10]}...")
        
        # Compute similarity matrix if multiple embeddings
        if len(embeddings.shape) > 1 and embeddings.shape[0] > 1:
            try:
                from sklearn.metrics.pairwise import cosine_similarity
                sim_matrix = cosine_similarity(embeddings)
                print(f"\nSimilarity Matrix Statistics:")
                print(f"  Min similarity: {sim_matrix.min():.4f}")
                print(f"  Max similarity: {sim_matrix.max():.4f}")
                print(f"  Mean similarity: {sim_matrix.mean():.4f}")
                
                # Find most similar pairs
                np.fill_diagonal(sim_matrix, -1)  # Ignore self-similarity
                max_sim = sim_matrix.max()
                max_indices = np.where(sim_matrix == max_sim)
                print(f"  Most similar pair: indices {max_indices[0][0]} and {max_indices[1][0]} (similarity: {max_sim:.4f})")
            except ImportError:
                print("\nNote: sklearn not available - skipping similarity analysis")
                print("Install with: pip install scikit-learn")
    else:
        print("No numpy array embeddings found in the data structure")


def search_similar_embeddings(data, query_index: int = 0, top_k: int = 5):
    """Find embeddings similar to a query embedding."""
    print("\n" + "=" * 60)
    print(f"SIMILARITY SEARCH (Query Index: {query_index})")
    print("=" * 60)
    
    embeddings = None
    
    # Extract embeddings
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, np.ndarray):
                embeddings = value
                break
    elif isinstance(data, list) and len(data) > 0 and isinstance(data[0], np.ndarray):
        embeddings = np.array(data)
    elif isinstance(data, np.ndarray):
        embeddings = data
    
    if embeddings is None or len(embeddings.shape) < 2:
        print("Cannot perform similarity search - need multiple embeddings")
        return
    
    if query_index >= embeddings.shape[0]:
        print(f"Query index {query_index} out of range (max: {embeddings.shape[0] - 1})")
        return
    
    from sklearn.metrics.pairwise import cosine_similarity
    query = embeddings[query_index].reshape(1, -1)
    similarities = cosine_similarity(query, embeddings)[0]
    
    # Get top-k similar (excluding self)
    similarities[query_index] = -1
    top_indices = similarities.argsort()[-top_k:][::-1]
    
    print(f"\nTop {top_k} most similar embeddings to index {query_index}:")
    for i, idx in enumerate(top_indices):
        print(f"  {i+1}. Index {idx}: similarity = {similarities[idx]:.4f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="View and analyze embeddings from pickle files")
    parser.add_argument("--file", type=str, required=True, help="Path to embeddings pickle file")
    parser.add_argument("--stats", action="store_true", help="Show detailed statistics")
    parser.add_argument("--search", type=int, help="Search for similar embeddings to this index")
    parser.add_argument("--top-k", type=int, default=5, help="Number of similar embeddings to show")
    
    args = parser.parse_args()
    
    if not Path(args.file).exists():
        print(f"Error: File '{args.file}' not found")
        exit(1)
    
    print(f"Loading embeddings from: {args.file}")
    data = load_pickle_embeddings(args.file)
    
    display_embeddings_info(data)
    
    if args.stats:
        display_embedding_stats(data)
    
    if args.search is not None:
        search_similar_embeddings(data, args.search, args.top_k)
