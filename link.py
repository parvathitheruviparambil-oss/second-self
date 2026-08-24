"""
link.py - Auto-link related wiki notes using semantic embeddings.

Phase 2.2: Connect the Dots
Uses TF-IDF with sklearn to compute embeddings and find related notes.
(Fallback from sentence-transformers due to torch installation issues on Windows)
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import WIKI_DIR, EMBEDDINGS_DIR, LINK_THRESHOLD


# Global model cache
_tfidf_vectorizer = None
_tfidf_matrix = None
_note_ids = []


def load_embedding_model():
    """Initialize the TF-IDF vectorizer."""
    global _tfidf_vectorizer
    if _tfidf_vectorizer is None:
        print("Initializing TF-IDF vectorizer...")
        _tfidf_vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
    return _tfidf_vectorizer


def compute_embedding(text: str) -> np.ndarray:
    """Compute embedding vector for given text using TF-IDF."""
    model = load_embedding_model()
    return model.transform([text]).toarray()[0]


def get_embedding_path(note_id: str) -> Path:
    """Get the path for an embedding cache file."""
    return EMBEDDINGS_DIR / f"{note_id}.npy"


def get_embeddings_index_path() -> Path:
    """Get the path for the embeddings index JSON."""
    return EMBEDDINGS_DIR / "index.json"


def load_embeddings_index() -> Dict:
    """Load the embeddings index from disk."""
    index_path = get_embeddings_index_path()
    if index_path.exists():
        with open(index_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"note_ids": [], "updated_at": None}


def save_embeddings_index(index: Dict):
    """Save the embeddings index to disk."""
    index_path = get_embeddings_index_path()
    EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(index, f, indent=2)


def cosine_similarity_vec(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    return cosine_similarity(a.reshape(1, -1), b.reshape(1, -1))[0][0]


def parse_wiki_note(note_path: Path) -> Dict:
    """Parse a wiki note file and extract metadata and content."""
    with open(note_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Parse frontmatter
    frontmatter_match = re.match(r'^---\n(.*?)\n---\n(.*)$', content, re.DOTALL)
    if frontmatter_match:
        frontmatter_text = frontmatter_match.group(1)
        body = frontmatter_match.group(2).strip()
        
        # Parse YAML frontmatter
        frontmatter = {}
        for line in frontmatter_text.split('\n'):
            if ':' in line and not line.strip().startswith('-'):
                key, value = line.split(':', 1)
                frontmatter[key.strip()] = value.strip()
        
        # Remove any existing links from frontmatter to avoid duplication
        if 'links' in frontmatter:
            del frontmatter['links']
        
        return {
            'path': note_path,
            'relative_path': str(note_path.relative_to(WIKI_DIR)),
            'frontmatter': frontmatter,
            'body': body,
            'id': frontmatter.get('id', ''),
            'full_content': f"{frontmatter_text}\n{body}"
        }
    
    # No frontmatter
    return {
        'path': note_path,
        'relative_path': str(note_path.relative_to(WIKI_DIR)),
        'frontmatter': {},
        'body': content.strip(),
        'id': note_path.stem,
        'full_content': content
    }


def load_all_wiki_notes() -> List[Dict]:
    """Load all wiki notes from the wiki directory."""
    notes = []
    for md_file in WIKI_DIR.rglob("*.md"):
        if md_file.name == '.gitkeep':
            continue
        if md_file.name == '.manifest.json':
            continue
        notes.append(parse_wiki_note(md_file))
    return notes


def get_or_compute_embedding(note: Dict, tfidf_matrix: np.ndarray, note_index: int) -> np.ndarray:
    """Get embedding from the pre-computed TF-IDF matrix."""
    return tfidf_matrix[note_index]


def find_related_notes(target_note: Dict, all_notes: List[Dict], tfidf_matrix: np.ndarray, target_index: int, threshold: float = LINK_THRESHOLD, max_links: int = 5) -> List[Tuple[Dict, float]]:
    """Find notes related to the target note based on embedding similarity."""
    target_embedding = tfidf_matrix[target_index]
    
    similarities = []
    for i, note in enumerate(all_notes):
        if i == target_index:
            continue
        
        note_embedding = tfidf_matrix[i]
        similarity = cosine_similarity_vec(target_embedding, note_embedding)
        
        if similarity >= threshold:
            similarities.append((note, similarity))
    
    # Sort by similarity (descending) and limit to max_links
    similarities.sort(key=lambda x: x[1], reverse=True)
    return similarities[:max_links]


def has_link(note: Dict, target_relative_path: str) -> bool:
    """Check if note already has a link to the target."""
    # Check frontmatter links
    links = note['frontmatter'].get('links', [])
    if isinstance(links, str):
        links = [links]
    
    for link in links:
        if isinstance(link, dict) and link.get('path') == target_relative_path:
            return True
        if isinstance(link, str) and link == target_relative_path:
            return True
    
    # Check body for wiki-link format
    wiki_link_pattern = rf'\[\[{re.escape(target_relative_path)}\]\]'
    if re.search(wiki_link_pattern, note['body']):
        return True
    
    return False


def insert_links(note: Dict, links: List[Tuple[Dict, float]]) -> Dict:
    """Insert all related links into the note's body."""
    # Remove existing ## Related section to rebuild it
    body = note['body']
    body = re.sub(r'\n## Related\n.*$', '', body, flags=re.DOTALL).strip()
    
    if not links:
        return note
    
    # Add ## Related section with all links
    body += '\n\n## Related\n'
    for target_note, weight in links:
        target_path = target_note['relative_path'].replace('\\', '/')
        link_line = f"- [[{target_path}]] (similarity: {weight:.2f})"
        body += f"{link_line}\n"
    
    note['body'] = body
    return note


def update_frontmatter_links(note: Dict, links: List[Tuple[Dict, float]]) -> Dict:
    """Update the frontmatter links array with paths and weights."""
    links_data = []
    
    for target_note, weight in links:
        links_data.append({
            'path': target_note['relative_path'].replace('\\', '/'),
            'weight': round(weight, 3)
        })
    
    note['frontmatter']['links'] = links_data
    return note


def write_wiki_note(note: Dict):
    """Write the note back to disk with updated frontmatter and body."""
    # Build frontmatter string
    frontmatter_lines = ['---']
    for key, value in note['frontmatter'].items():
        if isinstance(value, list):
            # Handle list values (like links)
            frontmatter_lines.append(f"{key}:")
            for item in value:
                if isinstance(item, dict):
                    # Handle dict items
                    item_str = json.dumps(item)
                    frontmatter_lines.append(f"  - {item_str}")
                else:
                    frontmatter_lines.append(f"  - {item}")
        else:
            frontmatter_lines.append(f"{key}: {value}")
    frontmatter_lines.append('---')
    
    frontmatter_str = '\n'.join(frontmatter_lines)
    
    # Clean up the body - remove any existing frontmatter-like content
    body = note['body']
    # Remove any duplicate frontmatter markers that might have been added
    body = re.sub(r'^---\n.*?\n---\n', '', body, flags=re.DOTALL)
    
    full_content = f"{frontmatter_str}\n\n{body}"
    
    with open(note['path'], 'w', encoding='utf-8') as f:
        f.write(full_content)


def link_all(threshold: float = LINK_THRESHOLD, max_links: int = 5):
    """Main entry point: link all wiki notes."""
    print(f"Loading wiki notes from {WIKI_DIR}...")
    notes = load_all_wiki_notes()
    print(f"Found {len(notes)} wiki notes")
    
    if len(notes) < 1:
        print("No wiki notes found. Run classify.py first to create wiki notes from raw captures.")
        return
    
    if len(notes) < 2:
        print("Only 1 note found. Need at least 2 notes to create links.")
        # Still create the embeddings index with the single note
        print("Creating embeddings index with single note...")
    else:
        print("Processing multiple notes for linking...")
    
    # Ensure embeddings directory exists
    EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Build corpus for TF-IDF
    print("Building TF-IDF corpus...")
    corpus = []
    for note in notes:
        text = f"{note['frontmatter'].get('title', '')} {note['frontmatter'].get('summary', '')} {note['body']}"
        corpus.append(text)
    
    # Fit TF-IDF vectorizer and transform corpus
    print("Computing TF-IDF embeddings...")
    vectorizer = load_embedding_model()
    tfidf_matrix = vectorizer.fit_transform(corpus).toarray()
    
    # Process each note
    links_created = 0
    for i, note in enumerate(notes):
        print(f"Processing note {i+1}/{len(notes)}: {note['relative_path']}")
        
        # Find related notes
        related = find_related_notes(note, notes, tfidf_matrix, i, threshold, max_links)
        
        if related:
            print(f"  Found {len(related)} related notes")
            
            # Update frontmatter with links
            note = update_frontmatter_links(note, related)
            
            # Insert links into body
            note = insert_links(note, related)
            
            # Write back to disk
            write_wiki_note(note)
            links_created += len(related)
        else:
            print("  No related notes found above threshold")
    
    # Always update embeddings index, even if no links were created
    print("Updating embeddings index...")
    index = {
        "note_ids": [note['id'] for note in notes],
        "updated_at": str(Path(__file__).stat().st_mtime),
        "method": "tfidf"
    }
    save_embeddings_index(index)
    
    print(f"\nLinking complete!")
    print(f"Total links created: {links_created}")
    print(f"Embeddings index saved to: {get_embeddings_index_path()}")
    print(f"Total notes in index: {len(index['note_ids'])}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Auto-link related wiki notes")
    parser.add_argument("--threshold", type=float, default=LINK_THRESHOLD, 
                        help="Similarity threshold for linking (default: 0.75)")
    parser.add_argument("--max-links", type=int, default=5,
                        help="Maximum links per note (default: 5)")
    
    args = parser.parse_args()
    
    link_all(threshold=args.threshold, max_links=args.max_links)
