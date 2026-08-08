#!/usr/bin/env python3
"""
SecondSelf - Phase 2.1: The Librarian (Auto-Classify)
PARA classification using Groq API to organize raw captures into wiki notes.
"""

import json
import re
import sys
import time
import argparse
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

import yaml
import requests

from config import RAW_DIR, WIKI_DIR, GROQ_API_KEY, GROQ_MODEL


# Ensure wiki directory structure exists
for para in ["projects", "areas", "resources", "archives"]:
    (WIKI_DIR / para).mkdir(parents=True, exist_ok=True)


MANIFEST_PATH = WIKI_DIR / ".manifest.json"


def load_raw_captures() -> List[Path]:
    """List files in raw/ that are not in the manifest."""
    manifest = load_manifest()
    processed_ids = set(manifest.get("processed_raw_ids", []))
    
    raw_files = []
    for file_path in RAW_DIR.glob("*"):
        if file_path.is_file() and not file_path.name.startswith("."):
            # Skip .meta.json files (they're sidecars)
            if not file_path.name.endswith(".meta.json"):
                raw_files.append(file_path)
    
    # Filter out already processed files by reading their IDs
    unprocessed = []
    for file_path in raw_files:
        try:
            meta = read_raw_capture(file_path)
            raw_id = meta.get("id")
            if raw_id and raw_id not in processed_ids:
                unprocessed.append(file_path)
        except Exception:
            # If we can't read the file, include it anyway
            unprocessed.append(file_path)
    
    return unprocessed


def read_raw_capture(file_path: Path) -> Dict[str, Any]:
    """Parse frontmatter + body from a raw capture file."""
    content = file_path.read_text(encoding="utf-8")
    
    # Parse YAML frontmatter
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            frontmatter_text = parts[1]
            body = parts[2].strip()
            meta = yaml.safe_load(frontmatter_text)
            meta["body"] = body
            return meta
    
    # If no frontmatter, treat entire content as body
    return {
        "body": content,
        "id": None,
        "captured_at": None,
        "source_type": "unknown"
    }


def classify_capture(content: str) -> Dict[str, Any]:
    """Use Groq API to classify content into PARA categories."""
    # Truncate content to ~4000 chars to avoid token limits
    truncated_content = content[:4000]
    
    system_prompt = """You are a knowledge organizer. Classify captures using the PARA method:
- projects: active efforts with a deadline
- areas: ongoing responsibilities
- resources: reference material for future use
- archives: inactive/completed items

Return ONLY valid JSON:
{
  "category": "projects|areas|resources|archives",
  "title": "Short descriptive title",
  "tags": ["tag1", "tag2"],
  "summary": "One sentence summary"
}"""
    
    user_prompt = f"""Classify this capture:
---
{truncated_content}
---"""
    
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
    
    # Retry logic with exponential backoff
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            content_text = result["choices"][0]["message"]["content"]
            classification = json.loads(content_text)
            
            # Validate required fields
            required_fields = ["category", "title", "tags", "summary"]
            for field in required_fields:
                if field not in classification:
                    raise ValueError(f"Missing required field: {field}")
            
            # Validate category is one of the PARA categories
            valid_categories = ["projects", "areas", "resources", "archives"]
            if classification["category"] not in valid_categories:
                raise ValueError(f"Invalid category: {classification['category']}")
            
            return classification
            
        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # Exponential backoff: 1, 2, 4 seconds
                print(f"API request failed (attempt {attempt + 1}/{max_retries}): {e}", file=sys.stderr)
                if hasattr(e, 'response') and e.response is not None:
                    print(f"Response body: {e.response.text}", file=sys.stderr)
                print(f"Retrying in {wait_time}s...", file=sys.stderr)
                time.sleep(wait_time)
            else:
                error_msg = f"Failed to classify after {max_retries} attempts: {e}"
                if hasattr(e, 'response') and e.response is not None:
                    error_msg += f"\nResponse: {e.response.text}"
                raise Exception(error_msg)
        except json.JSONDecodeError as e:
            raise Exception(f"Failed to parse LLM response as JSON: {e}")
        except (KeyError, ValueError) as e:
            raise Exception(f"Invalid classification response: {e}")


def slugify(title: str) -> str:
    """Convert title to safe filename: lowercase, hyphens, no special chars."""
    # Convert to lowercase
    slug = title.lower()
    # Replace spaces and special chars with hyphens
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    # Limit length
    slug = slug[:100]
    return slug


def write_wiki_note(meta: Dict[str, Any], content: str, classification: Dict[str, Any]) -> Path:
    """Write a wiki note to the appropriate PARA folder."""
    raw_id = meta.get("id")
    category = classification["category"]
    title = classification["title"]
    tags = classification["tags"]
    summary = classification["summary"]
    
    # Generate slug and filename
    slug = slugify(title)
    filename = f"{slug}.md"
    wiki_path = WIKI_DIR / category / filename
    
    # Build wiki note frontmatter
    wiki_meta = {
        "id": raw_id,
        "raw_id": raw_id,
        "para_category": category,
        "tags": tags,
        "summary": summary,
        "created_at": datetime.now().isoformat(),
        "links": []
    }
    
    # Preserve original metadata if available
    if "captured_at" in meta:
        wiki_meta["captured_at"] = meta["captured_at"]
    if "source_type" in meta:
        wiki_meta["source_type"] = meta["source_type"]
    if "url" in meta:
        wiki_meta["url"] = meta["url"]
    if "original_filename" in meta:
        wiki_meta["original_filename"] = meta["original_filename"]
    
    # Write frontmatter + body
    frontmatter = yaml.dump(wiki_meta, default_flow_style=False, sort_keys=False)
    full_content = f"---\n{frontmatter}---\n{content}"
    
    wiki_path.write_text(full_content, encoding="utf-8")
    
    return wiki_path


def load_manifest() -> Dict[str, Any]:
    """Load the manifest file, creating it if it doesn't exist."""
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    else:
        return {"processed_raw_ids": []}


def save_manifest(manifest: Dict[str, Any]) -> None:
    """Save the manifest file."""
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def update_manifest(raw_id: str) -> None:
    """Add a raw ID to the manifest as processed."""
    manifest = load_manifest()
    if raw_id not in manifest["processed_raw_ids"]:
        manifest["processed_raw_ids"].append(raw_id)
        save_manifest(manifest)


def classify_single(raw_file: Path) -> Optional[Path]:
    """Classify a single raw capture and write to wiki."""
    try:
        # Read raw capture
        meta = read_raw_capture(raw_file)
        raw_id = meta.get("id")
        
        if not raw_id:
            print(f"Warning: No ID found in {raw_file.name}, skipping", file=sys.stderr)
            return None
        
        # Get content for classification
        content = meta.get("body", "")
        
        # Classify using Groq API
        print(f"Classifying {raw_file.name}...", file=sys.stderr)
        classification = classify_capture(content)
        
        # Write wiki note
        wiki_path = write_wiki_note(meta, content, classification)
        
        # Update manifest
        update_manifest(raw_id)
        
        print(f"[OK] Classified as {classification['category']}: {wiki_path.relative_to(WIKI_DIR)}")
        return wiki_path
        
    except Exception as e:
        print(f"Error classifying {raw_file.name}: {e}", file=sys.stderr)
        return None


def classify_all() -> List[Path]:
    """Process all unprocessed raw captures."""
    unprocessed = load_raw_captures()
    
    if not unprocessed:
        print("No unprocessed captures found.")
        return []
    
    print(f"Found {len(unprocessed)} unprocessed captures")
    
    wiki_paths = []
    for raw_file in unprocessed:
        result = classify_single(raw_file)
        if result:
            wiki_paths.append(result)
    
    print(f"\nClassified {len(wiki_paths)} captures successfully")
    return wiki_paths


def main():
    parser = argparse.ArgumentParser(
        description="SecondSelf Classification Pipeline - PARA classify raw captures"
    )
    
    parser.add_argument(
        "--one",
        metavar="RAW_FILE",
        help="Classify a single raw file"
    )
    
    args = parser.parse_args()
    
    if not GROQ_API_KEY:
        print("Error: GROQ_API_KEY not set in .env file", file=sys.stderr)
        sys.exit(1)
    
    try:
        if args.one:
            # Classify single file
            raw_file = Path(args.one)
            if not raw_file.exists():
                print(f"Error: File not found: {args.one}", file=sys.stderr)
                sys.exit(1)
            
            result = classify_single(raw_file)
            if result:
                print(f"\nWiki note created: {result}")
            else:
                sys.exit(1)
        else:
            # Classify all unprocessed
            classify_all()
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
