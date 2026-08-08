import json
from pathlib import Path

# Read the graph.json file
graph_path = Path(__file__).parent / "graph.json"
if graph_path.exists():
    with open(graph_path, 'r', encoding='utf-8') as f:
        graph_data = json.load(f)
else:
    print("graph.json not found, creating sample data...")
    graph_data = {
        "metadata": {
            "node_count": 10,
            "edge_count": 8,
            "generated_at": "2026-08-07T00:00:00"
        },
        "nodes": [
            {"id": "projects/secondself", "label": "SecondSelf", "para_category": "projects", "tags": ["knowledge", "graph"], "summary": "Personal knowledge management system", "content_preview": "SecondSelf is a personal knowledge management system", "full_path": "wiki/projects/secondself.md"},
            {"id": "areas/productivity", "label": "Productivity", "para_category": "areas", "tags": ["self-improvement"], "summary": "Productivity techniques and tools", "content_preview": "Methods to improve personal productivity", "full_path": "wiki/areas/productivity.md"},
            {"id": "resources/para-method", "label": "PARA Method", "para_category": "resources", "tags": ["organization"], "summary": "Projects, Areas, Resources, Archives", "content_preview": "PARA method for organizing knowledge", "full_path": "wiki/resources/para-method.md"},
            {"id": "resources/rag-systems", "label": "RAG Systems", "para_category": "resources", "tags": ["AI", "retrieval"], "summary": "Retrieval Augmented Generation", "content_preview": "Introduction to RAG systems", "full_path": "wiki/resources/rag-systems.md"},
            {"id": "archives/old-notes", "label": "Old Notes", "para_category": "archives", "tags": [], "summary": "Archived notes from 2023", "content_preview": "Old notes for reference", "full_path": "wiki/archives/old-notes.md"},
            {"id": "projects/learning-ml", "label": "Learning ML", "para_category": "projects", "tags": ["machine learning"], "summary": "Machine learning study project", "content_preview": "Studying machine learning concepts", "full_path": "wiki/projects/learning-ml.md"},
            {"id": "areas/health", "label": "Health", "para_category": "areas", "tags": ["wellness"], "summary": "Health and wellness tracking", "content_preview": "Health tracking and wellness", "full_path": "wiki/areas/health.md"},
            {"id": "resources/python", "label": "Python", "para_category": "resources", "tags": ["programming"], "summary": "Python programming resources", "content_preview": "Python tutorials and resources", "full_path": "wiki/resources/python.md"},
            {"id": "projects/build-self-organizing-knowledge-brain", "label": "Build Self Organizing Knowledge Brain", "para_category": "projects", "tags": null, "summary": "Create a system to automatically classify and link notes using the PARA method", "content_preview": "I want to build a self-organizing knowledge brain that can automatically classify and link my notes using PARA method and embeddings", "full_path": "wiki/projects/build-self-organizing-knowledge-brain.md"},
            {"id": "resources/force-directed-layouts-for-graph-visualization", "label": "Force Directed Layouts For Graph Visualization", "para_category": "resources", "tags": ["graph visualization", "force-directed layouts"], "summary": "Force-directed layouts are suitable for visualizing graphs.", "content_preview": "Force-directed layouts are good for graph visualization", "full_path": "wiki/resources/force-directed-layouts-for-graph-visualization.md"}
        ],
        "edges": [
            {"source": "projects/secondself", "target": "resources/para-method", "weight": 0.9, "type": "semantic_similarity"},
            {"source": "projects/secondself", "target": "resources/rag-systems", "weight": 0.8, "type": "semantic_similarity"},
            {"source": "projects/secondself", "target": "projects/build-self-organizing-knowledge-brain", "weight": 0.95, "type": "semantic_similarity"},
            {"source": "projects/secondself", "target": "resources/force-directed-layouts-for-graph-visualization", "weight": 0.7, "type": "semantic_similarity"},
            {"source": "areas/productivity", "target": "resources/para-method", "weight": 0.6, "type": "semantic_similarity"},
            {"source": "projects/learning-ml", "target": "resources/rag-systems", "weight": 0.85, "type": "semantic_similarity"},
            {"source": "projects/learning-ml", "target": "resources/python", "weight": 0.75, "type": "semantic_similarity"},
            {"source": "areas/health", "target": "areas/productivity", "weight": 0.5, "type": "semantic_similarity"}
        ]
    }

# Read the static HTML file
html_path = Path(__file__).parent / "static" / "graph.html"
with open(html_path, 'r', encoding='utf-8') as f:
    html_content = f.read()

# Inline the graph data
graph_json = json.dumps(graph_data, indent=2, ensure_ascii=False)
html_content = html_content.replace(
    "fetch('../graph.json')",
    f"Promise.resolve({{ json: () => Promise.resolve({graph_json}) }})"
)

# Write the inline HTML file
output_path = Path(__file__).parent / "static" / "graph_inline.html"
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(html_content)

print(f"Inline HTML generated at: {output_path}")
print("Open this file directly in your browser (no server needed)")
