import json
from pathlib import Path
import sys

# Add parent directory to path to import config
sys.path.insert(0, str(Path(__file__).parent))

try:
    from build_graph import build_graph, render_graph_html
    
    # Build graph first to ensure latest data
    print("Building graph...")
    graph_data = build_graph()
    
    # Generate inline HTML
    print("Generating inline HTML...")
    html_content = render_graph_html(graph_data)
    
    # Write the inline HTML file
    output_path = Path(__file__).parent / "static" / "graph_inline.html"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"Inline HTML generated at: {output_path}")
    print("Open this file directly in your browser (no server needed)")
    
except Exception as e:
    print(f"Error: {e}")
    print("Falling back to direct file reading...")
    
    # Fallback: Read the graph.json file directly
    graph_path = Path(__file__).parent / "graph.json"
    if graph_path.exists():
        with open(graph_path, 'r', encoding='utf-8') as f:
            graph_data = json.load(f)
    else:
        print("Error: graph.json not found. Please run build_graph.py first.")
        sys.exit(1)
    
    # Read the static HTML file
    html_path = Path(__file__).parent / "static" / "graph.html"
    with open(html_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    # Inline the graph data and disable sample data warning
    graph_json = json.dumps(graph_data, indent=2, ensure_ascii=False)
    html_content = html_content.replace(
        "fetch('../graph.json')",
        f"Promise.resolve({{ json: () => Promise.resolve({graph_json}) }})"
    )
    html_content = html_content.replace(
        "let usingSampleData = false;",
        "let usingSampleData = false;"  # Keep this as false since we're using real data
    )
    # Remove the file:// protocol check that forces sample data
    html_content = html_content.replace(
        """if (window.location.protocol !== 'file:') {
            graphPromise = fetch('../graph.json')
                .then(response => {
                    if (!response.ok) {
                        throw new Error('Could not load graph.json');
                    }
                    return response.json();
                })
                .catch(error => {
                    console.warn('Failed to load graph.json, using sample data:', error);
                    usingSampleData = true;
                    return getSampleGraphData();
                });
        } else {
            // Running from file://, use sample data
            usingSampleData = true;
            graphPromise = Promise.resolve(getSampleGraphData());
        }""",
        """// Using inlined real data
        graphPromise = Promise.resolve(graph_data);"""
    )
    # Remove the demo warning display code
    html_content = html_content.replace(
        """// Show demo warning if using sample data
                if (usingSampleData) {
                    document.getElementById('demo-warning').style.display = 'block';
                }""",
        """// Demo warning disabled - using real data"""
    )
    # Remove the demo warning element entirely
    html_content = html_content.replace(
        """<p id="demo-warning" style="display: none; color: #ff9800; font-size: 0.85em; margin-top: 5px;">⚠️ Demo Mode - Using sample data. Run build_graph.py to generate your real graph.</p>""",
        ""
    )
    
    # Write the inline HTML file
    output_path = Path(__file__).parent / "static" / "graph_inline.html"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"Inline HTML generated at: {output_path}")
    print("Open this file directly in your browser (no server needed)")