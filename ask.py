#!/usr/bin/env python3
"""
ask.py - Phase 4.1: Ask Your Brain (RAG)
Natural-language Q&A over your knowledge using RAG retrieval + LLM synthesis.
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import requests

# Try to import streamlit for caching, but don't fail if not available
try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False
from sklearn.feature_extraction.text import TfidfVectorizer as TFIDFVectorizerType

from config import WIKI_DIR, EMBEDDINGS_DIR, GROQ_API_KEY, GROQ_MODEL, RAG_TOP_K

# Global model cache
_tfidf_vectorizer = None
_tfidf_matrix = None
_note_ids = []
_notes_cache = {}


def load_embedding_model():
    """Initialize the TF-IDF vectorizer (cached)."""
    global _tfidf_vectorizer
    if _tfidf_vectorizer is None:
        print("Initializing TF-IDF vectorizer...")
        _tfidf_vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
    return _tfidf_vectorizer


# Streamlit-cached version for use in app.py
# Apply decorator only when Streamlit is available
if HAS_STREAMLIT:
    @st.cache_resource
    def get_cached_embedding_model():
        """Streamlit-cached version of the embedding model loader."""
        print("Initializing TF-IDF vectorizer (cached)...")
        return TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
else:
    get_cached_embedding_model = load_embedding_model


def embed_query(question: str, model=None) -> np.ndarray:
    """Compute embedding vector for the query using TF-IDF."""
    if model is None:
        model = load_embedding_model()
    return model.transform([question]).toarray()[0]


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


def load_all_embeddings() -> Tuple[np.ndarray, List[str], List[Dict], any]:
    """Load all embeddings and corresponding note IDs from cache."""
    global _tfidf_matrix, _note_ids, _notes_cache, _tfidf_vectorizer
    
    # Load embeddings index
    index_path = EMBEDDINGS_DIR / "index.json"
    if not index_path.exists():
        raise FileNotFoundError(f"Embeddings index not found at {index_path}. Run link.py first.")
    
    with open(index_path, 'r', encoding='utf-8') as f:
        index = json.load(f)
    
    note_ids = index.get("note_ids", [])
    
    # Load all wiki notes
    notes = load_all_wiki_notes()
    
    # Create ID to note mapping
    id_to_note = {note['id']: note for note in notes if note['id']}
    
    # Build TF-IDF matrix from all notes
    model = load_embedding_model()
    all_texts = [note['full_content'] for note in notes]
    tfidf_matrix = model.fit_transform(all_texts).toarray()
    
    _tfidf_matrix = tfidf_matrix
    _note_ids = note_ids
    _notes_cache = id_to_note
    _tfidf_vectorizer = model
    
    return tfidf_matrix, note_ids, id_to_note, model


def cosine_similarity_vec(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    return cosine_similarity(a.reshape(1, -1), b.reshape(1, -1))[0][0]


def retrieve_notes(query_vec: np.ndarray, top_k: int = RAG_TOP_K, similarity_threshold: float = 0.05) -> List[Tuple[Dict, float]]:
    """Retrieve top-k most similar notes based on cosine similarity."""
    tfidf_matrix, note_ids, id_to_note, model = load_all_embeddings()
    
    similarities = []
    for i, note_id in enumerate(note_ids):
        if note_id not in id_to_note:
            continue
        
        note_embedding = tfidf_matrix[i]
        similarity = cosine_similarity_vec(query_vec, note_embedding)
        
        # Apply score floor
        if similarity >= similarity_threshold:
            note = id_to_note[note_id]
            similarities.append((note, similarity))
    
    # Sort by similarity (descending) and limit to top_k
    similarities.sort(key=lambda x: x[1], reverse=True)
    return similarities[:top_k]


def build_context(notes: List[Tuple[Dict, float]], max_tokens: int = 2000) -> str:
    """Build context string from retrieved notes for LLM consumption."""
    context_parts = []
    current_tokens = 0
    
    for note, score in notes:
        # Create excerpt (first 500 chars or so)
        excerpt = note['body'][:500]
        if len(note['body']) > 500:
            excerpt += "..."
        
        # Format with source and score
        source_line = f"[Source: {note['relative_path']} (similarity: {score:.2f})]"
        note_text = f"{source_line}\n{excerpt}\n"
        
        # Rough token estimation (4 chars per token)
        note_tokens = len(note_text) // 4
        
        if current_tokens + note_tokens > max_tokens:
            break
        
        context_parts.append(note_text)
        current_tokens += note_tokens
    
    return "\n---\n".join(context_parts)


def synthesize_answer(question: str, context: str) -> str:
    """Use Groq API to synthesize answer from retrieved context."""
    system_prompt = """You are a helpful assistant that answers questions based ONLY on the provided context notes.
Follow these rules:
1. Answer using only information from the provided context
2. If the context doesn't contain enough information to answer the question, say "I don't have enough information in your notes to answer this question."
3. Be concise but thorough
4. Cite the sources you used by referencing their file paths
5. Do not make up information or use outside knowledge"""

    user_prompt = f"""Context from my notes:
---
{context}
---

Question: {question}"""

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.3
    }
    
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        
        result = response.json()
        answer = result["choices"][0]["message"]["content"]
        return answer
        
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to call Groq API: {e}")


def ask(question: str, top_k: int = RAG_TOP_K) -> Dict:
    """
    Main API: Ask a question and get answer with sources.
    
    Returns:
        {
            "answer": "The synthesized answer",
            "sources": [
                {
                    "path": "wiki/resources/para-method.md",
                    "score": 0.89,
                    "excerpt": "PARA stands for..."
                }
            ],
            "model": "llama-3.3-70b-versatile"
        }
    """
    # Step 1: Load embeddings and get fitted model
    tfidf_matrix, note_ids, id_to_note, model = load_all_embeddings()
    
    # Step 2: Embed the query using the fitted model
    try:
        query_vec = model.transform([question]).toarray()[0]
    except Exception as e:
        raise Exception(f"Failed to embed query: {e}")
    
    # Step 3: Retrieve relevant notes
    retrieved_notes = retrieve_notes(query_vec, top_k=top_k)
    
    if not retrieved_notes:
        return {
            "answer": "I don't have enough information in your notes to answer this question.",
            "sources": [],
            "model": GROQ_MODEL
        }
    
    # Step 3: Build context
    context = build_context(retrieved_notes)
    
    # Step 4: Synthesize answer
    answer = synthesize_answer(question, context)
    
    # Step 5: Format sources
    sources = []
    for note, score in retrieved_notes:
        excerpt = note['body'][:200]
        if len(note['body']) > 200:
            excerpt += "..."
        sources.append({
            "path": note['relative_path'],
            "score": round(score, 3),
            "excerpt": excerpt
        })
    
    return {
        "answer": answer,
        "sources": sources,
        "model": GROQ_MODEL
    }


def main():
    """CLI interface for ask.py."""
    if len(sys.argv) < 2:
        print("Usage: python ask.py \"Your question here\"")
        print("Example: python ask.py \"What projects am I working on?\"")
        sys.exit(1)
    
    question = " ".join(sys.argv[1:])
    
    try:
        result = ask(question)
        
        print(f"\nAnswer:\n{result['answer']}\n")
        
        if result['sources']:
            print(f"Sources:")
            for i, source in enumerate(result['sources'], 1):
                print(f"{i}. {source['path']} (score: {source['score']})")
                print(f"   {source['excerpt']}\n")
        else:
            print("No sources found.")
        
        print(f"Model: {result['model']}")
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()