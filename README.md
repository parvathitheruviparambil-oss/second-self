# 🧠 SecondSelf

A personal knowledge management system that transforms your notes into an intelligent, searchable knowledge graph powered by AI.

![SecondSelf](https://img.shields.io/badge/SecondSelf-Knowledge%20Graph-blue)
![Python](https://img.shields.io/badge/Python-3.8+-green)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-red)
![License](https://img.shields.io/badge/License-MIT-yellow)

## ✨ Features

- **📝 Smart Note Capture**: Capture text notes, URLs, and files with automatic metadata extraction
- **🏷️ AI-Powered Classification**: Automatically categorize notes using the PARA method (Projects, Areas, Resources, Archives)
- **🔗 Semantic Linking**: Automatically discover connections between your notes using AI embeddings
- **🕸️ Interactive Knowledge Graph**: Visualize your knowledge as an interactive graph with PARA-based color coding
- **🤖 Ask Your Brain**: Natural language Q&A over your knowledge using RAG (Retrieval Augmented Generation)
- **💾 Data Management**: Export/import your entire knowledge base as backup files
- **🚀 Easy Deployment**: Deploy to Streamlit Cloud or run locally with Docker

## 🎯 How It Works

SecondSelf follows a four-stage pipeline:

1. **Capture**: Add notes, URLs, or files to your knowledge base
2. **Classify**: AI automatically categorizes content using the PARA method
3. **Link**: Semantic embeddings discover connections between related notes
4. **Explore**: Interactive graph visualization and AI-powered Q&A

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Groq API key from [console.groq.com](https://console.groq.com)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/parvathitheruviparambil-oss/second-self.git
   cd second-self
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your GROQ_API_KEY
   ```

5. **Run the application**
   ```bash
   streamlit run app.py
   ```

The app will open in your browser at `http://localhost:8501`

## 📖 Usage

### Adding Notes

1. Open the Streamlit app
2. In the sidebar, choose "Text Note" or "URL"
3. Enter your content and click "Save & Process"
4. The note will be automatically classified and linked

### Exploring Your Knowledge Graph

- Navigate to the "Knowledge Graph" tab
- Interact with the visualization:
  - **Hover** over nodes to see details
  - **Drag** nodes to rearrange the graph
  - **Zoom** with mouse wheel
  - **Click** to focus on specific areas

### Asking Questions

1. Go to the "Ask Your Brain" tab
2. Enter a natural language question
3. Get AI-generated answers with source citations from your notes

### Data Management

- **Export**: Download your entire knowledge base as a ZIP file
- **Import**: Restore from a previous backup
- Regular backups are recommended, especially on Streamlit Cloud

## 🏗️ Architecture

### Core Components

- **`capture.py`**: Note capture pipeline with metadata extraction
- **`classify.py`**: AI-powered classification using Groq API
- **`link.py`**: Semantic linking using embeddings
- **`build_graph.py`**: Knowledge graph construction and visualization
- **`ask.py`**: RAG-based Q&A system
- **`app.py`**: Streamlit web interface

### Data Structure

```
second-self/
├── raw/           # Captured notes before processing
├── wiki/          # Processed notes with PARA organization
├── embeddings/    # Vector embeddings for semantic search
├── graph.json     # Knowledge graph data
└── config.py      # Configuration and environment variables
```

## 🎨 PARA Method

SecondSelf organizes knowledge using the [PARA method](https://fortelabs.co/para/):

- **Projects**: Active endeavors with defined goals
- **Areas**: Ongoing responsibilities without completion
- **Resources**: Topics of interest and reference material
- **Archives**: Completed projects and inactive items

## 🔧 Configuration

Edit your `.env` file to customize:

```env
GROQ_API_KEY=your_api_key_here
GROQ_MODEL=openai/gpt-oss-20b
EMBEDDING_MODEL=all-MiniLM-L6-v2
LINK_THRESHOLD=0.75
RAG_TOP_K=5
```

## 🌐 Deployment

### Streamlit Cloud (Recommended)

1. Push your code to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repository
4. Add `GROQ_API_KEY` in app secrets
5. Deploy with `app.py` as entry point

### Docker

```bash
# Build and run locally
docker-compose up -d

# For production
docker build -t secondself .
docker run -p 8501:8501 --env-file .env secondself
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed deployment instructions.

## 🧪 CLI Usage

You can also use SecondSelf from the command line:

```bash
# Capture a note
python capture.py "Your note text here"

# Capture a URL
python capture.py --url https://example.com

# Ask a question
python ask.py "What projects am I working on?"

# Build the graph
python build_graph.py
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Built with [Streamlit](https://streamlit.io)
- Powered by [Groq](https://groq.com) for AI processing
- Inspired by the [PARA method](https://fortelabs.co/para/)
- Graph visualization with [vis.js](https://visjs.org)

## 📞 Support

For issues and questions:
- Open an issue on GitHub
- Check the [DEPLOYMENT.md](DEPLOYMENT.md) for deployment help
- Review the [docs/](docs/) directory for additional documentation

## 🌐 Live Demo

Try SecondSelf now at [second-self-your-second-brain.streamlit.app](https://second-self-your-second-brain.streamlit.app/)

No installation required - just click and start exploring!

---

**Transform your notes into intelligent knowledge with SecondSelf 🧠**

