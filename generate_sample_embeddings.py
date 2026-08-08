"""
generate_sample_embeddings.py - Generate sample embeddings and save as pickle file.

This creates sample embeddings for testing the view_embeddings.py script.
"""

import pickle
import numpy as np
from pathlib import Path


def generate_sample_embeddings(num_embeddings: int = 10, dimension: int = 384):
    """Generate random sample embeddings."""
    print(f"Generating {num_embeddings} sample embeddings of dimension {dimension}")
    
    # Generate random embeddings (normalized to unit length for cosine similarity)
    embeddings = np.random.randn(num_embeddings, dimension)
    embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
    
    # Create a dictionary with embeddings and metadata
    data = {
        'embeddings': embeddings,
        'note_ids': [f'note_{i:04d}' for i in range(num_embeddings)],
        'dimension': dimension,
        'method': 'sample_random',
        'created_at': str(np.datetime64('now'))
    }
    
    return data


def save_embeddings_pickle(data, output_path: str):
    """Save embeddings to a pickle file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'wb') as f:
        pickle.dump(data, f)
    
    print(f"Saved embeddings to: {output_path}")
    print(f"  File size: {output_path.stat().st_size} bytes")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate sample embeddings for testing")
    parser.add_argument("--output", type=str, default="data/embeddings.pkl", 
                        help="Output path for pickle file")
    parser.add_argument("--num", type=int, default=10, 
                        help="Number of embeddings to generate")
    parser.add_argument("--dim", type=int, default=384, 
                        help="Dimension of embeddings")
    
    args = parser.parse_args()
    
    data = generate_sample_embeddings(args.num, args.dim)
    save_embeddings_pickle(data, args.output)
    
    print("\nYou can now view these embeddings using:")
    print(f"  python view_embeddings.py --file {args.output}")
    print(f"  python view_embeddings.py --file {args.output} --stats")
