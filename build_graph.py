"""
build_graph.py - Convert wiki notes into a knowledge graph

This module parses the wiki directory structure, extracts links from frontmatter
and wiki-style [[links]], and builds a graph data structure suitable for visualization.
"""

import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import yaml

from config import WIKI_DIR, GRAPH_PATH


def parse_wiki_notes() -> Dict[str, Dict[str, Any]]:
    """
    Walk wiki/ directory, load frontmatter + body from all .md files.
    
    Returns:
        Dict mapping note IDs (relative paths without .md) to note data
    """
    notes = {}
    
    # Walk through all subdirectories in wiki/
    for md_file in WIKI_DIR.rglob("*.md"):
        # Skip .gitkeep and other special files
        if md_file.name == ".gitkeep":
            continue
            
        # Read file content
        try:
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            print(f"Warning: Could not read {md_file}: {e}")
            continue
        
        # Parse frontmatter
        frontmatter = {}
        body = content
        
        # Check for YAML frontmatter (between --- markers)
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                try:
                    frontmatter = yaml.safe_load(parts[1])
                    body = parts[2].strip()
                except yaml.YAMLError as e:
                    print(f"Warning: Could not parse frontmatter in {md_file}: {e}")
                    body = content
        
        # Generate node ID (relative path from wiki/ without .md extension)
        relative_path = md_file.relative_to(WIKI_DIR)
        node_id = str(relative_path.with_suffix('')).replace('\\', '/')  # Normalize to forward slashes
        
        # Store note data
        notes[node_id] = {
            'frontmatter': frontmatter,
            'body': body,
            'full_path': str(md_file),
            'relative_path': str(relative_path)
        }
    
    return notes


def extract_links(note: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Parse frontmatter links + [[wiki-links]] from a note.
    
    Args:
        note: Note dictionary containing frontmatter and body
        
    Returns:
        List of link dictionaries with 'path' and 'weight' keys
    """
    links = []
    frontmatter = note.get('frontmatter', {})
    body = note.get('body', '')
    
    # Extract links from frontmatter 'links' field
    if 'links' in frontmatter:
        frontmatter_links = frontmatter['links']
        if isinstance(frontmatter_links, list):
            for link in frontmatter_links:
                if isinstance(link, dict):
                    # Handle dict format: {"path": "...", "weight": 0.82}
                    if 'path' in link:
                        links.append({
                            'path': link['path'],
                            'weight': link.get('weight', 0.5)
                        })
                elif isinstance(link, str):
                    # Handle string format: "resources/rag-patterns"
                    links.append({
                        'path': link,
                        'weight': 0.5
                    })
    
    # Extract wiki-style [[links]] from body
    wiki_link_pattern = r'\[\[([^\]]+)\]\]'
    wiki_links = re.findall(wiki_link_pattern, body)
    
    for link_text in wiki_links:
        # Extract weight if present in format: [[link]] (similarity: 0.50)
        weight = 0.5
        path = link_text
        
        # Check for similarity annotation
        similarity_match = re.search(r'\(similarity:\s*([\d.]+)\)', link_text)
        if similarity_match:
            weight = float(similarity_match.group(1))
            # Remove the similarity annotation from the path
            path = re.sub(r'\s*\(similarity:\s*[\d.]+\)', '', link_text)
        
        links.append({
            'path': path.strip(),
            'weight': weight
        })
    
    return links


def build_nodes(notes: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Create node objects from notes.
    
    Args:
        notes: Dictionary of notes from parse_wiki_notes()
        
    Returns:
        List of node dictionaries
    """
    nodes = []
    
    for node_id, note_data in notes.items():
        frontmatter = note_data.get('frontmatter', {})
        body = note_data.get('body', '')
        
        # Extract PARA category from the path (first directory component)
        para_category = 'uncategorized'
        path_parts = node_id.split('/')
        if len(path_parts) >= 1:
            para_category = path_parts[0]
        
        # Create label from filename (last component)
        label = path_parts[-1].replace('-', ' ').replace('_', ' ').title()
        # Remove any "Areas" or "Resources" prefix from label for cleaner display
        if len(path_parts) > 1:
            label = label.replace(f" {path_parts[0].title()} ", " ")
        
        # Create content preview (first 200 chars)
        content_preview = body[:200] if len(body) > 200 else body
        
        # Build node object
        node = {
            'id': node_id,
            'label': label,
            'para_category': para_category,
            'tags': frontmatter.get('tags', []),
            'summary': frontmatter.get('summary', ''),
            'content_preview': content_preview,
            'full_path': note_data['full_path']
        }
        
        nodes.append(node)
    
    return nodes


def build_edges(notes: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Create edge objects from links between notes.
    
    Args:
        notes: Dictionary of notes from parse_wiki_notes()
        
    Returns:
        List of edge dictionaries
    """
    edges = []
    seen_edges = set()
    
    for node_id, note_data in notes.items():
        links = extract_links(note_data)
        
        for link in links:
            target_path = link['path']
            weight = link['weight']
            
            # Normalize target path (ensure it's a valid node ID)
            # Remove .md extension if present
            if target_path.endswith('.md'):
                target_path = target_path[:-3]
            
            # Normalize path separators to forward slashes
            target_path = target_path.replace('\\', '/')
            
            # Check if target exists in our notes
            if target_path not in notes:
                # Try to find partial matches (e.g., if target is "para-method-overview" 
                # and we have "resources/para-method-overview")
                possible_matches = [nid for nid in notes.keys() if nid.endswith(target_path)]
                if possible_matches:
                    target_path = possible_matches[0]
                else:
                    continue
            
            # Create edge
            edge = {
                'source': node_id,
                'target': target_path,
                'weight': weight,
                'type': 'semantic_similarity'
            }
            
            # Deduplicate edges (avoid bidirectional duplicates)
            edge_key = tuple(sorted([node_id, target_path]))
            if edge_key not in seen_edges:
                seen_edges.add(edge_key)
                edges.append(edge)
    
    return edges


def export_graph(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]], output_path: Path = GRAPH_PATH) -> None:
    """
    Write graph data to JSON file with metadata.
    
    Args:
        nodes: List of node dictionaries
        edges: List of edge dictionaries
        output_path: Path to write the graph JSON file
    """
    graph_data = {
        'metadata': {
            'node_count': len(nodes),
            'edge_count': len(edges),
            'generated_at': datetime.now().isoformat()
        },
        'nodes': nodes,
        'edges': edges
    }
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write to file
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(graph_data, f, indent=2, ensure_ascii=False)
    
    print(f"Graph exported to {output_path}")
    print(f"  Nodes: {len(nodes)}")
    print(f"  Edges: {len(edges)}")


def build_graph() -> Dict[str, Any]:
    """
    Public API to build the knowledge graph.
    
    Returns:
        Dictionary containing nodes, edges, and metadata
    """
    print("Building knowledge graph...")
    
    # Parse wiki notes
    print("  Parsing wiki notes...")
    notes = parse_wiki_notes()
    print(f"  Found {len(notes)} notes")
    
    # Build nodes
    print("  Building nodes...")
    nodes = build_nodes(notes)
    
    # Build edges
    print("  Building edges...")
    edges = build_edges(notes)
    
    # Export graph
    print("  Exporting graph...")
    export_graph(nodes, edges)
    
    # Return graph data
    graph_data = {
        'metadata': {
            'node_count': len(nodes),
            'edge_count': len(edges),
            'generated_at': datetime.now().isoformat()
        },
        'nodes': nodes,
        'edges': edges
    }
    
    return graph_data


def render_graph_html(graph_data: Dict[str, Any] = None) -> str:
    """
    Generate HTML string for graph visualization, useful for Streamlit injection.
    
    Args:
        graph_data: Optional graph data dictionary. If None, loads from GRAPH_PATH.
        
    Returns:
        HTML string containing the graph visualization
    """
    from pathlib import Path
    
    # Load graph data if not provided
    if graph_data is None:
        if GRAPH_PATH.exists():
            with open(GRAPH_PATH, 'r', encoding='utf-8') as f:
                graph_data = json.load(f)
        else:
            # Build graph if file doesn't exist
            graph_data = build_graph()
    
    # Inline the graph data as JSON (minified for cleaner HTML)
    graph_json = json.dumps(graph_data, ensure_ascii=False)
    
    # Generate the complete HTML with inlined data
    html_template = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SecondSelf Knowledge Graph</title>
    <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
    <style type="text/css">
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 0;
            background-color: #1a1a2e;
            color: #eee;
        }}
        
        #header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            text-align: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.3);
        }}
        
        #header h1 {{
            margin: 0;
            font-size: 2em;
            font-weight: 300;
        }}
        
        #header p {{
            margin: 10px 0 0 0;
            opacity: 0.8;
            font-size: 0.9em;
        }}
        
        #graph-container {{
            width: 100%;
            height: calc(100vh - 120px);
            position: relative;
        }}
        
        #mynetwork {{
            width: 100%;
            height: 100%;
            background-color: #1a1a2e;
        }}
        
        #tooltip {{
            position: absolute;
            background: rgba(0, 0, 0, 0.9);
            color: #fff;
            padding: 12px;
            border-radius: 8px;
            pointer-events: none;
            max-width: 300px;
            z-index: 1000;
            display: none;
            box-shadow: 0 4px 15px rgba(0,0,0,0.4);
            border: 1px solid rgba(255,255,255,0.1);
        }}
        
        #tooltip h3 {{
            margin: 0 0 8px 0;
            font-size: 1.1em;
            color: #fff;
            border-bottom: 1px solid rgba(255,255,255,0.2);
            padding-bottom: 6px;
        }}
        
        #tooltip .category {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 0.75em;
            margin-bottom: 8px;
            text-transform: capitalize;
        }}
        
        #tooltip .summary {{
            font-size: 0.9em;
            line-height: 1.4;
            margin-bottom: 8px;
            color: #ddd;
        }}
        
        #tooltip .preview {{
            font-size: 0.85em;
            color: #aaa;
            font-style: italic;
            border-top: 1px solid rgba(255,255,255,0.1);
            padding-top: 8px;
            margin-top: 8px;
        }}
        
        #tooltip .tags {{
            margin-top: 8px;
            font-size: 0.8em;
        }}
        
        #tooltip .tag {{
            display: inline-block;
            background: rgba(255,255,255,0.1);
            padding: 2px 6px;
            border-radius: 4px;
            margin-right: 4px;
            margin-bottom: 4px;
        }}
        
        #legend {{
            position: absolute;
            bottom: 20px;
            right: 20px;
            background: rgba(0, 0, 0, 0.8);
            padding: 15px;
            border-radius: 8px;
            z-index: 100;
            border: 1px solid rgba(255,255,255,0.1);
        }}
        
        #legend h4 {{
            margin: 0 0 10px 0;
            font-size: 0.9em;
            color: #fff;
        }}
        
        .legend-item {{
            display: flex;
            align-items: center;
            margin: 5px 0;
            font-size: 0.85em;
        }}
        
        .legend-color {{
            width: 16px;
            height: 16px;
            border-radius: 50%;
            margin-right: 8px;
        }}
        
        #loading {{
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
            color: #fff;
        }}
        
        .spinner {{
            border: 4px solid rgba(255,255,255,0.1);
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 15px;
        }}
        
        @keyframes spin {{
            0% {{ transform: rotate(0deg); }}
            100% {{ transform: rotate(360deg); }}
        }}
        
        #stats {{
            position: absolute;
            top: 20px;
            right: 20px;
            background: rgba(0, 0, 0, 0.8);
            padding: 10px 15px;
            border-radius: 8px;
            z-index: 100;
            font-size: 0.85em;
            border: 1px solid rgba(255,255,255,0.1);
        }}
    </style>
</head>
<body>
    <div id="header">
        <h1>🧠 SecondSelf Knowledge Graph</h1>
        <p>Interactive visualization of your personal knowledge base</p>
    </div>
    
    <div id="graph-container">
        <div id="loading">
            <div class="spinner"></div>
            <p>Loading graph data...</p>
        </div>
        <div id="mynetwork"></div>
        <div id="tooltip"></div>
        <div id="stats"></div>
        <div id="legend">
            <h4>PARA Categories</h4>
            <div class="legend-item">
                <div class="legend-color" style="background: #4A90D9;"></div>
                <span>Projects</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background: #50C878;"></div>
                <span>Areas</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background: #F5A623;"></div>
                <span>Resources</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background: #9B9B9B;"></div>
                <span>Archives</span>
            </div>
        </div>
    </div>

    <script type="text/javascript">
        // PARA color mapping
        const PARA_COLORS = {{
            'projects': '#4A90D9',
            'areas': '#50C878',
            'resources': '#F5A623',
            'archives': '#9B9B9B',
            'uncategorized': '#E74C3C'
        }};

        // Inlined graph data
        const graph_data = {graph_json};

        // Use inlined real data
        let graphPromise = Promise.resolve(graph_data);
        let usingSampleData = false;

        // Initialize network when data is loaded
        graphPromise.then(function(data) {{
            // Hide loading spinner
            document.getElementById('loading').style.display = 'none';
            
            // Update stats
            const statsDiv = document.getElementById('stats');
            statsDiv.innerHTML = 'Nodes: ' + data.metadata.node_count + '<br>Edges: ' + data.metadata.edge_count;
            
            // Create nodes array for vis.js
            const nodes = new vis.DataSet(data.nodes.map(function(node) {{
                return {{
                    id: node.id,
                    label: node.label,
                    color: {{
                        background: PARA_COLORS[node.para_category] || PARA_COLORS['uncategorized'],
                        border: PARA_COLORS[node.para_category] || PARA_COLORS['uncategorized']
                    }},
                    font: {{ color: '#fff' }},
                    title: node.summary || node.content_preview
                }};
            }}));
            
            // Create edges array for vis.js
            const edges = new vis.DataSet(data.edges.map(function(edge) {{
                return {{
                    from: edge.source,
                    to: edge.target,
                    width: Math.max(1, edge.weight * 3),
                    color: {{ color: 'rgba(255,255,255,0.3)', highlight: '#667eea' }},
                    arrows: {{ to: {{ enabled: true, scaleFactor: 0.5 }} }}
                }};
            }}));
            
            // Create network
            const container = document.getElementById('mynetwork');
            const networkData = {{
                nodes: nodes,
                edges: edges
            }};
            const options = {{
                physics: {{
                    enabled: true,
                    stabilization: {{ iterations: 100 }},
                    barnesHut: {{
                        gravitationalConstant: -2000,
                        centralGravity: 0.3,
                        springLength: 100,
                        springConstant: 0.04
                    }}
                }},
                interaction: {{
                    hover: true,
                    tooltipDelay: 200
                }},
                nodes: {{
                    size: 20,
                    borderWidth: 2,
                    shadow: true
                }}
            }};
            
            const network = new vis.Network(container, networkData, options);
            
            // Handle hover events for custom tooltip
            network.on('hoverNode', function(params) {{
                const nodeId = params.node;
                const nodeData = data.nodes.find(function(n) {{ return n.id === nodeId; }});
                
                if (nodeData) {{
                    const tooltip = document.getElementById('tooltip');
                    const categoryColor = PARA_COLORS[nodeData.para_category] || PARA_COLORS['uncategorized'];
                    
                    let tagsHtml = '';
                    if (nodeData.tags && nodeData.tags.length > 0) {{
                        tagsHtml = '<div class="tags">' + nodeData.tags.map(function(tag) {{
                            return '<span class="tag">' + tag + '</span>';
                        }}).join('') + '</div>';
                    }}
                    
                    tooltip.innerHTML = 
                        '<h3>' + nodeData.label + '</h3>' +
                        '<span class="category" style="background: ' + categoryColor + '">' + nodeData.para_category + '</span>' +
                        (nodeData.summary ? '<div class="summary">' + nodeData.summary + '</div>' : '') +
                        '<div class="preview">' + nodeData.content_preview + '</div>' +
                        tagsHtml;
                    
                    tooltip.style.display = 'block';
                    tooltip.style.left = (params.pointer.canvas.x + 20) + 'px';
                    tooltip.style.top = (params.pointer.canvas.y + 20) + 'px';
                }}
            }});
            
            network.on('blurNode', function() {{
                document.getElementById('tooltip').style.display = 'none';
            }});
        }}).catch(function(error) {{
            console.error('Error loading graph:', error);
            document.getElementById('loading').innerHTML = '<p style="color: #ff6b6b;">Error loading graph data</p>';
        }});
    </script>
</body>
</html>'''
    
    return html_template


def generate_inline_html(output_path: Path = None) -> None:
    """
    Generate a standalone HTML file with graph data inlined to avoid CORS issues.
    
    Args:
        output_path: Optional path for the output HTML file. Defaults to static/graph.html
    """
    from pathlib import Path
    
    if output_path is None:
        output_path = Path(__file__).parent / "static" / "graph_inline.html"
    
    # Generate the HTML with inlined data
    html_content = render_graph_html()
    
    # Write to file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"Inline HTML generated at: {output_path}")
    print(f"Open this file directly in your browser (no server needed)")


if __name__ == '__main__':
    # Build graph when run as script
    graph = build_graph()
    print("\nGraph built successfully!")
