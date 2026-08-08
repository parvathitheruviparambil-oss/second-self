#!/usr/bin/env python3
"""
SecondSelf - Phase 1: The Archivist
Capture pipeline for notes, URLs, and files with timestamp + unique ID.
"""

import uuid
import hashlib
import json
import sys
import argparse
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

import requests
from bs4 import BeautifulSoup
import yaml

from config import RAW_DIR


# Ensure raw directory exists
RAW_DIR.mkdir(parents=True, exist_ok=True)


def generate_id() -> str:
    """Generate a unique UUID4 string."""
    return str(uuid.uuid4())


def generate_filename(capture_id: str, ext: str) -> str:
    """Generate filename in format: YYYYMMDD_HHMMSS_{uuid8}.{ext}"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    uuid_short = capture_id[:8]
    return f"{timestamp}_{uuid_short}.{ext}"


def compute_hash(content: str) -> str:
    """Compute SHA-256 hex digest for dedup warnings."""
    return f"sha256:{hashlib.sha256(content.encode()).hexdigest()}"


def write_frontmatter(meta: Dict[str, Any], body: str) -> str:
    """Write YAML frontmatter + body for text files."""
    frontmatter = yaml.dump(meta, default_flow_style=False, sort_keys=False)
    return f"---\n{frontmatter}---\n{body}"


def capture_note(text: str) -> str:
    """Capture a text note to raw/ with frontmatter."""
    capture_id = generate_id()
    timestamp = datetime.now().isoformat()
    content_hash = compute_hash(text)
    
    meta = {
        "id": capture_id,
        "captured_at": timestamp,
        "source_type": "note",
        "content_hash": content_hash
    }
    
    filename = generate_filename(capture_id, "md")
    filepath = RAW_DIR / filename
    
    content = write_frontmatter(meta, text)
    filepath.write_text(content, encoding="utf-8")
    
    return capture_id


def capture_url(url: str) -> str:
    """Fetch a URL, extract title, and save with frontmatter."""
    capture_id = generate_id()
    timestamp = datetime.now().isoformat()
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        title = soup.title.string.strip() if soup.title else url
        
        # Extract first paragraph as excerpt
        excerpt = ""
        if soup.p:
            excerpt = soup.p.get_text(strip=True)
        
        content = f"# {title}\n\nSource: {url}\n\n{excerpt}"
        content_hash = compute_hash(content)
        
        meta = {
            "id": capture_id,
            "captured_at": timestamp,
            "source_type": "link",
            "url": url,
            "content_hash": content_hash
        }
        
        filename = generate_filename(capture_id, "md")
        filepath = RAW_DIR / filename
        
        full_content = write_frontmatter(meta, content)
        filepath.write_text(full_content, encoding="utf-8")
        
        return capture_id
        
    except Exception as e:
        print(f"Error fetching URL: {e}", file=sys.stderr)
        # Still save the URL even if fetch fails
        content = f"# {url}\n\nFailed to fetch content."
        content_hash = compute_hash(content)
        
        meta = {
            "id": capture_id,
            "captured_at": timestamp,
            "source_type": "link",
            "url": url,
            "content_hash": content_hash,
            "fetch_error": str(e)
        }
        
        filename = generate_filename(capture_id, "md")
        filepath = RAW_DIR / filename
        
        full_content = write_frontmatter(meta, content)
        filepath.write_text(full_content, encoding="utf-8")
        
        return capture_id


def capture_file(file_path: str) -> str:
    """Copy a file into raw/ with sidecar metadata."""
    source_path = Path(file_path)
    
    if not source_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    capture_id = generate_id()
    timestamp = datetime.now().isoformat()
    original_filename = source_path.name
    ext = source_path.suffix.lstrip('.') or "bin"
    
    # Copy file to raw/
    filename = generate_filename(capture_id, ext)
    dest_path = RAW_DIR / filename
    
    if source_path.is_file():
        import shutil
        shutil.copy2(source_path, dest_path)
    else:
        raise ValueError(f"Path is not a file: {file_path}")
    
    # Create sidecar metadata
    meta = {
        "id": capture_id,
        "captured_at": timestamp,
        "source_type": "file",
        "original_filename": original_filename,
        "file_size": dest_path.stat().st_size
    }
    
    # For text files, also try to inline frontmatter
    text_extensions = {'.md', '.txt', '.py', '.js', '.html', '.css', '.json', '.yaml', '.yml'}
    if source_path.suffix.lower() in text_extensions:
        try:
            original_content = source_path.read_text(encoding="utf-8")
            content_hash = compute_hash(original_content)
            meta["content_hash"] = content_hash
            
            # Rewrite with frontmatter
            full_content = write_frontmatter(meta, original_content)
            dest_path.write_text(full_content, encoding="utf-8")
            
            return capture_id
        except Exception:
            # If text processing fails, keep binary copy with sidecar
            pass
    
    # For binary files or failed text processing, write sidecar JSON
    meta_path = RAW_DIR / f"{filename}.meta.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    
    return capture_id


def capture(text: Optional[str] = None, url: Optional[str] = None, file_path: Optional[str] = None) -> str:
    """
    Public API for capturing content.
    Returns the capture ID.
    """
    if url:
        return capture_url(url)
    elif file_path:
        return capture_file(file_path)
    elif text:
        return capture_note(text)
    else:
        raise ValueError("Must provide one of: text, url, or file_path")


def main():
    parser = argparse.ArgumentParser(
        description="SecondSelf Capture Pipeline - Capture notes, URLs, or files"
    )
    
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "text",
        nargs="?",
        help="Text note to capture (or read from stdin if no --url/--file)"
    )
    group.add_argument(
        "--url",
        help="URL to capture and fetch"
    )
    group.add_argument(
        "--file",
        help="File path to capture and copy"
    )
    
    args = parser.parse_args()
    
    try:
        # Handle stdin if no text argument provided and no url/file
        if not args.url and not args.file and not args.text:
            if not sys.stdin.isatty():
                text = sys.stdin.read()
                if text.strip():
                    capture_id = capture_note(text)
                    print(capture_id)
                    return
                else:
                    print("Error: No input provided via stdin", file=sys.stderr)
                    sys.exit(1)
            else:
                parser.print_help()
                sys.exit(1)
        
        # Capture based on arguments
        if args.url:
            capture_id = capture_url(args.url)
        elif args.file:
            capture_id = capture_file(args.file)
        elif args.text:
            capture_id = capture_note(args.text)
        else:
            parser.print_help()
            sys.exit(1)
        
        print(capture_id)
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
