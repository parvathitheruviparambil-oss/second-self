#!/usr/bin/env python3
"""
app.py - Phase 4.2: Streamlit App
Unified Streamlit app with Knowledge Graph and Ask Your Brain tabs.
"""

import json
import subprocess
import sys
import os
import zipfile
from io import BytesIO
from pathlib import Path
from datetime import datetime
import streamlit as st
from config import ROOT_DIR, GRAPH_PATH, WIKI_DIR, EMBEDDINGS_DIR

# Page configuration
st.set_page_config(
    page_title="SecondSelf",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)


def load_graph_stats():
    """Load graph statistics from graph.json."""
    if GRAPH_PATH.exists():
        with open(GRAPH_PATH, 'r', encoding='utf-8') as f:
            graph_data = json.load(f)
        return {
            "node_count": len(graph_data.get("nodes", [])),
            "edge_count": len(graph_data.get("edges", [])),
            "last_updated": datetime.fromtimestamp(GRAPH_PATH.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        }
    else:
        return {
            "node_count": 0,
            "edge_count": 0,
            "last_updated": "Never"
        }


def refresh_graph():
    """Re-run build_graph.py to refresh the graph."""
    try:
        with st.spinner("Rebuilding graph..."):
            result = subprocess.run(
                [sys.executable, "build_graph.py"],
                cwd=ROOT_DIR,
                capture_output=True,
                text=True,
                timeout=60
            )
            if result.returncode == 0:
                st.success("Graph refreshed successfully!")
                st.rerun()
            else:
                st.error(f"Failed to refresh graph: {result.stderr}")
    except subprocess.TimeoutExpired:
        st.error("Graph refresh timed out")
    except Exception as e:
        st.error(f"Error refreshing graph: {e}")


def render_knowledge_graph_tab():
    """Render the Knowledge Graph tab."""
    st.header("Knowledge Graph")
    
    # Load graph stats first
    stats = load_graph_stats()
    
    # Show stats
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Nodes", stats["node_count"])
    with col2:
        st.metric("Edges", stats["edge_count"])
    
    # Check if there's any data
    if stats["node_count"] == 0:
        st.warning("⚠️ No data found in your knowledge graph.")
        st.info("🧠 Getting Started:")
        st.markdown("""
        1. **Add your first note** - Go to the "Add New Note" section below
        2. **Process it** - Click "Save & Process" to classify and link your note
        3. **Build the graph** - The graph will automatically update after processing
        
        Your knowledge graph will grow as you add more notes!
        """)
        return
    
    if not GRAPH_PATH.exists():
        st.warning("⚠️ Graph file not found. Try clicking 'Full Refresh' in the Processing Pipeline section to rebuild the graph.")
        return
    
    # Import build_graph module to use render_graph_html function
    from build_graph import render_graph_html
    
    # Generate HTML with inlined graph data
    try:
        graph_html = render_graph_html()
        st.components.v1.html(graph_html, height=600)
    except Exception as e:
        st.error(f"Error rendering graph: {e}")
        st.info("Try clicking 'Full Refresh' in the Processing Pipeline section to rebuild the graph.")


def render_ask_your_brain_tab():
    """Render the Ask Your Brain tab."""
    st.header("Ask Your Brain")
    
    # Import ask module here to avoid issues with streamlit caching
    from ask import ask
    from config import EMBEDDINGS_DIR
    
    # Check if embeddings index exists
    embeddings_index_path = EMBEDDINGS_DIR / "index.json"
    if not embeddings_index_path.exists():
        st.warning("⚠️ Embeddings index not found. The 'Ask Your Brain' feature requires embeddings to work.")
        st.info("💡 Getting Started:")
        st.markdown("""
        1. **Add notes** - Go to the "Add New Note" section to capture your thoughts
        2. **Process them** - Use "Save & Process" to classify and link your notes
        3. **Create embeddings** - Click the "Link" button in the Processing Pipeline section
        4. **Ask questions** - Once embeddings are created, you can ask questions about your notes
        """)
        st.markdown("---")
        return
    
    st.write("Ask a question about your notes and get answers with source citations.")
    
    # Question input
    question = st.text_input(
        "Your question:",
        placeholder="e.g., What projects am I working on?",
        key="question_input"
    )
    
    # Ask button
    if st.button("Ask", key="ask_button"):
        if not question.strip():
            st.warning("Please enter a question.")
            return
        
        with st.spinner("Thinking..."):
            try:
                result = ask(question)
                
                # Display answer
                st.subheader("Answer")
                st.markdown(result['answer'])
                
                # Display sources
                if result['sources']:
                    st.subheader("Sources")
                    for i, source in enumerate(result['sources'], 1):
                        with st.expander(f"{i}. {source['path']} (score: {source['score']})"):
                            st.write(source['excerpt'])
                else:
                    st.info("No sources found.")
                
                # Display model info
                st.caption(f"Answer generated using: {result['model']}")
                
            except Exception as e:
                error_msg = str(e)
                if "Embeddings index not found" in error_msg:
                    st.error("❌ Embeddings index not found. Please run the 'Link' button in the Processing Pipeline section first to create embeddings.")
                    st.info("💡 The embeddings index is required for the 'Ask Your Brain' feature to work. Click 'Link' below to generate it.")
                else:
                    st.error(f"Error processing your question: {e}")


def run_classify():
    """Run classify.py to process raw captures."""
    try:
        with st.spinner("Classifying notes..."):
            result = subprocess.run(
                [sys.executable, "classify.py"],
                cwd=ROOT_DIR,
                capture_output=True,
                text=True,
                timeout=120
            )
            if result.returncode == 0:
                st.success("Classification complete!")
                return True
            else:
                st.error(f"Classification failed: {result.stderr}")
                return False
    except subprocess.TimeoutExpired:
        st.error("Classification timed out")
        return False
    except Exception as e:
        st.error(f"Error during classification: {e}")
        return False


def run_link():
    """Run link.py to create embeddings and links."""
    try:
        with st.spinner("Creating embeddings and links..."):
            result = subprocess.run(
                [sys.executable, "link.py"],
                cwd=ROOT_DIR,
                capture_output=True,
                text=True,
                timeout=120
            )
            if result.returncode == 0:
                st.success("Embeddings and links created!")
                return True
            else:
                error_output = result.stderr if result.stderr else result.stdout
                st.error(f"Link creation failed: {error_output}")
                return False
    except subprocess.TimeoutExpired:
        st.error("Link creation timed out")
        return False
    except Exception as e:
        st.error(f"Error during link creation: {e}")
        return False


def capture_note_from_ui(text: str) -> str:
    """Capture a note from the UI using capture.py functionality."""
    if not text or not text.strip():
        return None
    
    try:
        # Sanitize input
        sanitized_text = sanitize_input(text)
        
        # Import capture module
        import capture
        capture_id = capture.capture_note(sanitized_text)
        return capture_id
    except ValueError as e:
        st.error(f"Invalid input: {e}")
        return None
    except Exception as e:
        st.error(f"Failed to capture note: {e}")
        return None


def capture_url_from_ui(url: str) -> str:
    """Capture a URL from the UI using capture.py functionality."""
    if not url or not url.strip():
        return None
    
    try:
        # Validate URL
        if not validate_url(url):
            st.error("Invalid URL format. Please enter a valid URL starting with http:// or https://")
            return None
        
        # Import capture module
        import capture
        capture_id = capture.capture_url(url)
        return capture_id
    except Exception as e:
        st.error(f"Failed to capture URL: {e}")
        return None


def export_data():
    """Export all data as a ZIP file for backup."""
    memory_file = BytesIO()
    
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Export wiki directory
        if WIKI_DIR.exists():
            for root, dirs, files in os.walk(WIKI_DIR):
                for file in files:
                    if file == '.gitkeep':
                        continue
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, ROOT_DIR)
                    zf.write(file_path, arcname)
        
        # Export graph.json
        if GRAPH_PATH.exists():
            zf.write(GRAPH_PATH, 'graph.json')
        
        # Export embeddings
        if EMBEDDINGS_DIR.exists():
            for root, dirs, files in os.walk(EMBEDDINGS_DIR):
                for file in files:
                    if file == '.gitkeep':
                        continue
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, ROOT_DIR)
                    zf.write(file_path, arcname)
    
    memory_file.seek(0)
    return memory_file


def import_data(uploaded_file):
    """Import data from a ZIP file."""
    try:
        with zipfile.ZipFile(uploaded_file, 'r') as zf:
            # Extract to root directory
            zf.extractall(ROOT_DIR)
        return True, "Data imported successfully!"
    except Exception as e:
        return False, f"Failed to import data: {e}"


def sanitize_input(text: str, max_length: int = 10000) -> str:
    """Sanitize user input to prevent injection attacks."""
    if not text:
        return ""
    
    text = text.strip()
    
    # Limit length
    if len(text) > max_length:
        raise ValueError(f"Input too long (max {max_length} characters)")
    
    # Remove potential harmful characters (basic sanitization)
    # Remove null bytes and other control characters
    text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\r\t')
    
    return text


def validate_url(url: str) -> bool:
    """Basic URL validation."""
    if not url or not url.strip():
        return False
    
    url = url.strip()
    
    # Basic URL pattern check
    if not (url.startswith('http://') or url.startswith('https://')):
        return False
    
    # Length check
    if len(url) > 2048:
        return False
    
    return True


def health_check():
    """Health check for monitoring."""
    try:
        # Check critical directories
        checks = {
            "root_dir": ROOT_DIR.exists(),
            "wiki_dir": WIKI_DIR.exists(),
            "embeddings_dir": EMBEDDINGS_DIR.exists(),
        }
        
        # Check if modules can be imported
        try:
            import groq
            checks["groq_module"] = True
        except ImportError:
            checks["groq_module"] = False
        
        try:
            import sentence_transformers
            checks["sentence_transformers"] = True
        except ImportError:
            checks["sentence_transformers"] = False
        
        # Check environment variables
        checks["groq_api_key"] = bool(os.getenv("GROQ_API_KEY"))
        
        all_healthy = all(checks.values())
        
        return {
            "status": "healthy" if all_healthy else "degraded",
            "timestamp": datetime.now().isoformat(),
            "checks": checks
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }


def render_sidebar():
    """Render the sidebar with stats and controls."""
    with st.sidebar:
        st.title("🧠 SecondSelf")
        
        # Quick Start Guide for new users
        stats = load_graph_stats()
        if stats["node_count"] == 0:
            st.info("🚀 **Quick Start:**")
            st.markdown("""
            1. Add your first note below
            2. Click "Save & Process" 
            3. Watch your knowledge graph grow!
            """)
            st.markdown("---")
        
        # Health Status
        with st.expander("🏥 System Health", expanded=False):
            health = health_check()
            if health["status"] == "healthy":
                st.success("✅ All systems operational")
            elif health["status"] == "degraded":
                st.warning("⚠️ Some issues detected")
            else:
                st.error("❌ System unhealthy")
            
            # Show detailed checks
            for check_name, check_result in health.get("checks", {}).items():
                status_icon = "✅" if check_result else "❌"
                st.text(f"{status_icon} {check_name.replace('_', ' ').title()}")
        
        # Note Capture Section
        st.subheader("📝 Add New Note")
        
        capture_type = st.radio("Capture Type:", ["Text Note", "URL"], horizontal=True)
        
        if capture_type == "Text Note":
            note_text = st.text_area(
                "Enter your note:",
                placeholder="Type your note here...",
                height=100,
                max_chars=10000
            )
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("💾 Save & Process", key="save_note"):
                    if note_text.strip():
                        try:
                            capture_id = capture_note_from_ui(note_text)
                            if capture_id:
                                st.success(f"Note saved! ID: {capture_id[:8]}")
                                # Auto-process through pipeline
                                with st.spinner("Processing note and updating graph..."):
                                    st.info("Step 1/3: Classifying note...")
                                    classify_success = run_classify()
                                    if classify_success:
                                        st.info("Step 2/3: Creating embeddings and links...")
                                        link_success = run_link()
                                        if link_success:
                                            st.info("Step 3/3: Updating graph...")
                                            refresh_graph()
                                            st.success("✅ Note processed and graph updated!")
                                            st.rerun()
                                        else:
                                            st.error("❌ Note saved but linking failed. The embeddings index may be missing. Try running 'Full Refresh' in the Processing Pipeline section.")
                                    else:
                                        st.error("❌ Note saved but classification failed. Check if GROQ_API_KEY is configured correctly.")
                        except Exception as e:
                            st.error(f"❌ Error processing note: {e}")
            
            with col2:
                if st.button("📋 Clear", key="clear_note"):
                    st.rerun()
        
        else:  # URL capture
            url_text = st.text_input(
                "Enter URL:",
                placeholder="https://example.com"
            )
            
            if st.button("🔗 Save & Process", key="save_url"):
                if url_text.strip():
                    try:
                        capture_id = capture_url_from_ui(url_text)
                        if capture_id:
                            st.success(f"URL saved! ID: {capture_id[:8]}")
                            # Auto-process through pipeline
                            with st.spinner("Processing URL and updating graph..."):
                                st.info("Step 1/3: Classifying URL content...")
                                classify_success = run_classify()
                                if classify_success:
                                    st.info("Step 2/3: Creating embeddings and links...")
                                    link_success = run_link()
                                    if link_success:
                                        st.info("Step 3/3: Updating graph...")
                                        refresh_graph()
                                        st.success("✅ URL processed and graph updated!")
                                        st.rerun()
                                    else:
                                        st.error("❌ URL saved but linking failed. The embeddings index may be missing. Try running 'Full Refresh' in the Processing Pipeline section.")
                                else:
                                    st.error("❌ URL saved but classification failed. Check if GROQ_API_KEY is configured correctly.")
                    except Exception as e:
                        st.error(f"❌ Error processing URL: {e}")
                else:
                    st.warning("Please enter a URL")
        
        st.divider()
        
        # Data Management Section
        st.subheader("💾 Data Management")
        
        data_action = st.radio(
            "Action:",
            ["Export Data", "Import Data"],
            horizontal=True
        )
        
        if data_action == "Export Data":
            st.info("Export your wiki, graph, and embeddings as a ZIP file for backup.")
            if st.button("📥 Export All Data", key="export_data"):
                try:
                    data_zip = export_data()
                    st.download_button(
                        label="💾 Download Backup",
                        data=data_zip,
                        file_name=f"secondself_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                        mime="application/zip"
                    )
                except Exception as e:
                    st.error(f"Export failed: {e}")
        
        else:  # Import Data
            st.warning("⚠️ Importing will overwrite existing data!")
            uploaded_file = st.file_uploader(
                "Choose a backup ZIP file",
                type=['zip'],
                key="import_file"
            )
            if uploaded_file is not None:
                if st.button("📤 Import Data", key="import_data"):
                    success, message = import_data(uploaded_file)
                    if success:
                        st.success(message)
                        st.info("Please refresh the page to see imported data.")
                        if st.button("🔄 Refresh Now", key="refresh_after_import"):
                            st.rerun()
                    else:
                        st.error(message)
        
        st.divider()
        
        # Processing Pipeline
        st.subheader("⚙️ Processing Pipeline")
        
        pipeline_col1, pipeline_col2 = st.columns(2)
        with pipeline_col1:
            if st.button("🏷️ Classify", key="classify_btn"):
                run_classify()
        
        with pipeline_col2:
            if st.button("🔗 Link", key="link_btn"):
                run_link()
        
        if st.button("🔄 Full Refresh", key="full_refresh"):
            with st.spinner("Running full pipeline..."):
                st.info("Step 1/3: Classifying all notes...")
                classify_success = run_classify()
                if classify_success:
                    st.info("Step 2/3: Creating embeddings and links...")
                    link_success = run_link()
                    if link_success:
                        st.info("Step 3/3: Updating graph...")
                        refresh_graph()
                        st.success("✅ Full refresh complete!")
                        st.rerun()
                    else:
                        st.error("❌ Full refresh failed at linking step. Try running 'Link' separately for more details.")
                else:
                    st.error("❌ Full refresh failed at classification step. Check if GROQ_API_KEY is configured correctly.")
        
        st.divider()
        
        # Graph statistics
        st.subheader("📊 Statistics")
        stats = load_graph_stats()
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Nodes", stats["node_count"])
        with col2:
            st.metric("Edges", stats["edge_count"])
        
        st.caption(f"Last updated: {stats['last_updated']}")
        
        st.divider()
        
        # Quick refresh
        st.subheader("🎯 Quick Actions")
        if st.button("🔄 Refresh Graph Only", key="refresh_graph"):
            refresh_graph()
        
        st.divider()
        
        # Info
        st.subheader("ℹ️ About")
        st.info("""
        **SecondSelf** is your personal knowledge management system with:
        
        - **Capture**: Add notes, links, files
        - **Classify**: PARA organization  
        - **Link**: Semantic connections
        - **Graph**: Visual exploration
        - **Ask**: Q&A over your notes
        
        **Quick Workflow:**
        1. Add note/URL → Save
        2. Click "Full Refresh" 
        3. View updated graph
        4. Ask your brain questions
        """)


def main():
    """Main app entry point."""
    # Render sidebar
    render_sidebar()
    
    # Main content tabs
    tab1, tab2 = st.tabs(["Knowledge Graph", "Ask Your Brain"])
    
    with tab1:
        render_knowledge_graph_tab()
    
    with tab2:
        render_ask_your_brain_tab()


if __name__ == "__main__":
    main()