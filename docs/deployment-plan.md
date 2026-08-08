# SecondSelf — Streamlit Deployment Plan

> **Purpose:** Comprehensive guide for deploying the SecondSelf Streamlit application to production.  
> **Target Platform:** Streamlit Community Cloud  
> **Last Updated:** 2026-08-08

---

## Table of Contents

1. [Deployment Overview](#1-deployment-overview)
2. [Prerequisites](#2-prerequisites)
3. [Streamlit Cloud Deployment](#3-streamlit-cloud-deployment)
4. [Alternative Deployment Options](#4-alternative-deployment-options)
5. [Environment Configuration](#5-environment-configuration)
6. [Data Persistence Strategy](#6-data-persistence-strategy)
7. [Performance Optimization](#7-performance-optimization)
8. [Security Considerations](#8-security-considerations)
9. [Monitoring and Maintenance](#9-monitoring-and-maintenance)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. Deployment Overview

### 1.1 Application Architecture

The SecondSelf Streamlit app consists of:

- **Frontend:** Streamlit web interface (`app.py`)
- **Core Modules:**
  - `capture.py` - Note/URL/file ingestion
  - `classify.py` - PARA classification using Groq API
  - `link.py` - Embedding generation and semantic linking
  - `build_graph.py` - Knowledge graph construction
  - `ask.py` - RAG-based question answering
- **Data Storage:** Local file system (raw/, wiki/, embeddings/, graph.json)
- **External Dependencies:** Groq API for LLM operations

### 1.2 Deployment Requirements

| Requirement | Specification | Notes |
|---|---|---|
| **Platform** | Streamlit Community Cloud | Free tier available |
| **Python Version** | 3.10+ | Required for dependencies |
| **Memory** | Minimum 1GB RAM | 2GB+ recommended for ML operations |
| **Storage** | Persistent file system | For wiki, embeddings, graph data |
| **API Keys** | Groq API Key | Required for LLM functionality |

---

## 2. Prerequisites

### 2.1 Before Deployment

- [ ] **Groq API Key**: Obtain from [console.groq.com](https://console.groq.com)
- [ ] **GitHub Account**: Required for Streamlit Cloud deployment
- [ ] **Repository**: Project code pushed to GitHub
- [ ] **Dependencies**: All packages pinned in `requirements.txt`
- [ ] **Configuration**: Environment variables documented in `.env.example`

### 2.2 Local Testing

Before deploying, test the application locally:

```bash
# Activate virtual environment
source .venv/bin/activate  # Linux/Mac
# or
.venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your Groq API key

# Run the app locally
streamlit run app.py
```

Verify:
- [ ] App loads without errors
- [ ] Note capture works
- [ ] Classification pipeline runs
- [ ] Knowledge graph renders
- [ ] Ask Your Brain functionality works

---

## 3. Streamlit Cloud Deployment

### 3.1 Step-by-Step Deployment

#### Step 1: Prepare Repository

Ensure your repository is ready for deployment:

```bash
# Remove sensitive data from .env.example
# The .env.example should NOT contain real API keys
```

Update `.env.example` to use placeholders:

```bash
# Groq API Configuration
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Embedding Model
EMBEDDING_MODEL=all-MiniLM-L6-v2

# Linking Threshold
LINK_THRESHOLD=0.75

# RAG Configuration
RAG_TOP_K=5
```

#### Step 2: Create `packages.txt` (if needed)

If your application requires system-level dependencies, create `packages.txt`:

```txt
# Example system dependencies (if needed)
# build-essential
# libcurl4-openssl-dev
```

*Note: For SecondSelf, this is likely not needed as all dependencies are Python packages.*

#### Step 3: Push to GitHub

```bash
git add .
git commit -m "Prepare for Streamlit deployment"
git push origin main
```

#### Step 4: Deploy to Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Sign in with your GitHub account
3. Click "New app"
4. Configure deployment:
   - **Repository**: Select your SecondSelf repository
   - **Branch**: `main`
   - **Main file path**: `app.py`
   - **App URL**: Choose a memorable URL (e.g., `secondself-yourname`)
5. Click "Deploy"

#### Step 5: Configure Secrets

In the Streamlit Cloud dashboard:

1. Go to your app settings
2. Navigate to "Secrets" section
3. Add the following secrets:

```toml
GROQ_API_KEY="your_actual_groq_api_key"
GROQ_MODEL="llama-3.3-70b-versatile"
EMBEDDING_MODEL="all-MiniLM-L6-v2"
LINK_THRESHOLD="0.75"
RAG_TOP_K="5"
```

### 3.2 Streamlit Cloud Configuration

Create or update `.streamlit/config.toml` in your repository:

```toml
[theme]
primaryColor="#F63366"
backgroundColor="#FFFFFF"
secondaryBackgroundColor="#F0F2F6"
textColor="#262730"
font="sans serif"

[client]
showErrorDetails = false
maxUploadSize = 200

[logger]
level = "info"

[server]
maxUploadSize = 200
headless = true
```

### 3.3 Deployment Verification

After deployment, verify:

- [ ] App URL is accessible
- [ ] All pages load correctly
- [ ] Note capture works
- [ ] Pipeline processing completes
- [ ] API calls to Groq succeed
- [ ] Graph visualization renders

---

## 4. Alternative Deployment Options

### 4.1 Self-Hosted Deployment

For more control, deploy on your own infrastructure:

#### Option A: Docker Deployment

Create `Dockerfile`:

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p raw wiki embeddings static

# Expose Streamlit port
EXPOSE 8501

# Health check
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

# Run the app
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  secondself:
    build: .
    ports:
      - "8501:8501"
    environment:
      - GROQ_API_KEY=${GROQ_API_KEY}
      - GROQ_MODEL=llama-3.3-70b-versatile
      - EMBEDDING_MODEL=all-MiniLM-L6-v2
      - LINK_THRESHOLD=0.75
      - RAG_TOP_K=5
    volumes:
      - ./raw:/app/raw
      - ./wiki:/app/wiki
      - ./embeddings:/app/embeddings
      - ./graph.json:/app/graph.json
    restart: unless-stopped
```

Deploy:

```bash
docker-compose up -d
```

#### Option B: Cloud Providers

**AWS/Azure/GCP Deployment:**

1. Set up a virtual machine (EC2, Azure VM, GCE)
2. Install Docker and Docker Compose
3. Deploy using the Docker configuration above
4. Configure reverse proxy (nginx) for SSL/HTTPS
5. Set up domain and SSL certificates

### 4.2 PaaS Options

**Heroku:**

Create `Procfile`:

```
web: streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
```

Create `runtime.txt`:

```
python-3.10.13
```

Deploy:

```bash
heroku create your-app-name
git push heroku main
heroku config:set GROQ_API_KEY=your_key
```

**Railway/Render/Fly.io:**

Follow similar patterns with appropriate configuration files.

---

## 5. Environment Configuration

### 5.1 Required Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | Yes | - | Groq API key for LLM operations |
| `GROQ_MODEL` | No | `llama-3.3-70b-versatile` | Groq model to use |
| `EMBEDDING_MODEL` | No | `all-MiniLM-L6-v2` | Sentence transformer model |
| `LINK_THRESHOLD` | No | `0.75` | Similarity threshold for linking |
| `RAG_TOP_K` | No | `5` | Number of results for RAG |

### 5.2 Streamlit Secrets Management

In Streamlit Cloud, secrets are managed in the dashboard. For local development, create `.streamlit/secrets.toml`:

```toml
# .streamlit/secrets.toml (local only - never commit)
GROQ_API_KEY="your_local_dev_key"
GROQ_MODEL="llama-3.3-70b-versatile"
EMBEDDING_MODEL="all-MiniLM-L6-v2"
LINK_THRESHOLD="0.75"
RAG_TOP_K="5"
```

**Important:** Add `.streamlit/secrets.toml` to `.gitignore`:

```gitignore
# Streamlit secrets
.streamlit/secrets.toml
```

---

## 6. Data Persistence Strategy

### 6.1 Challenge: Streamlit Cloud File System

Streamlit Cloud's file system is **ephemeral** - files are reset when the app restarts. This affects:

- `raw/` - Captured notes
- `wiki/` - Organized notes
- `embeddings/` - Generated embeddings
- `graph.json` - Knowledge graph data

### 6.2 Solution: External Storage

#### Option A: Streamlit Cloud File Persistence (Limited)

Streamlit Cloud offers limited file persistence. The file system persists between runs but may be reset during updates.

**Workaround:** Use Streamlit's file upload/download for data export/import.

#### Option B: Cloud Storage Integration

Integrate cloud storage for persistent data:

**Google Cloud Storage:**

```python
# Add to requirements.txt
google-cloud-storage

# Example integration code
from google.cloud import storage
import os

def upload_to_gcs(local_path, bucket_name, object_name):
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(object_name)
    blob.upload_from_filename(local_path)

def download_from_gcs(bucket_name, object_name, local_path):
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(object_name)
    blob.download_to_filename(local_path)
```

**AWS S3:**

```python
# Add to requirements.txt
boto3

import boto3

def upload_to_s3(local_path, bucket_name, object_name):
    s3 = boto3.client('s3')
    s3.upload_file(local_path, bucket_name, object_name)

def download_from_s3(bucket_name, object_name, local_path):
    s3 = boto3.client('s3')
    s3.download_file(bucket_name, object_name, local_path)
```

#### Option C: Database Backend

Replace file-based storage with a database:

**SQLite (Simple):**

```python
import sqlite3
import json

def init_db():
    conn = sqlite3.connect('secondself.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notes (
            id TEXT PRIMARY KEY,
            content TEXT,
            frontmatter TEXT,
            created_at TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()
```

**PostgreSQL/MySQL (Production):**

Use cloud database services like:
- AWS RDS
- Google Cloud SQL
- Neon (serverless PostgreSQL)
- Supabase

#### Option D: Hybrid Approach (Recommended for MVP)

For initial deployment on Streamlit Cloud:

1. **Accept ephemeral storage** for demo purposes
2. **Add export/import functionality** to backup data
3. **Encourage users** to export important data regularly
4. **Migrate to persistent storage** when scaling

**Add to app.py:**

```python
import zipfile
from io import BytesIO

def export_data():
    """Export all data as a ZIP file."""
    memory_file = BytesIO()
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk('wiki'):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, 'wiki')
                zf.write(file_path, arcname)
        
        if os.path.exists('graph.json'):
            zf.write('graph.json', 'graph.json')
    
    memory_file.seek(0)
    return memory_file

def import_data(uploaded_file):
    """Import data from a ZIP file."""
    with zipfile.ZipFile(uploaded_file, 'r') as zf:
        zf.extractall('wiki')
        if 'graph.json' in zf.namelist():
            zf.extract('graph.json', '.')
```

---

## 7. Performance Optimization

### 7.1 Caching Strategy

Streamlit provides built-in caching. Use it for expensive operations:

```python
@st.cache_data(ttl=3600)  # Cache for 1 hour
def load_graph_stats():
    """Load and cache graph statistics."""
    # ... existing code ...
```

### 7.2 Lazy Loading

Load heavy resources only when needed:

```python
# Instead of importing at top level
# from sentence_transformers import SentenceTransformer

# Import within function when needed
def get_embedding_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL)
```

### 7.3 Resource Management

**Memory optimization:**

- Process large files in chunks
- Clear unused embeddings from memory
- Use efficient data structures (numpy arrays vs lists)

**CPU optimization:**

- Limit concurrent embedding generation
- Use async operations where possible
- Implement queue system for batch processing

### 7.4 Streamlit Performance Tips

```toml
# .streamlit/config.toml
[client]
maxCachedMessageAge = 3600  # Cache messages for 1 hour

[server]
maxMessageSize = 200  # Increase for large data
enableCORS = false
enableXsrfProtection = true
```

---

## 8. Security Considerations

### 8.1 API Key Security

- **Never commit** `.env` or `.streamlit/secrets.toml` to version control
- **Use environment variables** for all sensitive data
- **Rotate API keys** regularly
- **Monitor usage** on Groq console for unusual activity

### 8.2 Input Validation

Validate all user inputs:

```python
def sanitize_input(text: str) -> str:
    """Sanitize user input to prevent injection attacks."""
    # Remove potential harmful characters
    text = text.strip()
    # Limit length
    if len(text) > 10000:
        raise ValueError("Input too long")
    return text
```

### 8.3 File Upload Security

- Validate file types
- Limit file sizes
- Scan uploaded files for malware
- Store uploads outside web root

```python
ALLOWED_EXTENSIONS = {'.md', '.txt', '.pdf', '.png', '.jpg'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

def validate_upload(uploaded_file):
    """Validate uploaded file."""
    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"File type {ext} not allowed")
    if uploaded_file.size > MAX_FILE_SIZE:
        raise ValueError("File too large")
```

### 8.4 Rate Limiting

Implement rate limiting to prevent abuse:

```python
import time
from collections import defaultdict

class RateLimiter:
    def __init__(self, max_calls=10, window=60):
        self.max_calls = max_calls
        self.window = window
        self.calls = defaultdict(list)
    
    def is_allowed(self, user_id):
        now = time.time()
        user_calls = self.calls[user_id]
        # Remove old calls
        self.calls[user_id] = [c for c in user_calls if now - c < self.window]
        if len(self.calls[user_id]) >= self.max_calls:
            return False
        self.calls[user_id].append(now)
        return True

rate_limiter = RateLimiter(max_calls=10, window=60)
```

---

## 9. Monitoring and Maintenance

### 9.1 Logging

Implement comprehensive logging:

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('secondself.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
```

### 9.2 Error Tracking

Integrate error tracking (e.g., Sentry):

```python
# Add to requirements.txt
sentry-sdk

import sentry_sdk

sentry_sdk.init(
    dsn="your-sentry-dsn",
    traces_sample_rate=1.0,
)
```

### 9.3 Health Checks

Implement health check endpoint:

```python
# Add to app.py
@st.experimental_memo
def health_check():
    """Health check for monitoring."""
    try:
        # Check critical dependencies
        import groq
        import sentence_transformers
        
        # Check file system
        assert ROOT_DIR.exists()
        
        return {"status": "healthy", "timestamp": datetime.now().isoformat()}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
```

### 9.4 Backup Strategy

**Automated Backups:**

```python
import shutil
from datetime import datetime

def backup_data():
    """Create timestamped backup of data directories."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = ROOT_DIR / f"backups/backup_{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    
    # Copy wiki directory
    if WIKI_DIR.exists():
        shutil.copytree(WIKI_DIR, backup_dir / "wiki")
    
    # Copy graph.json
    if GRAPH_PATH.exists():
        shutil.copy2(GRAPH_PATH, backup_dir / "graph.json")
    
    # Copy embeddings
    if EMBEDDINGS_DIR.exists():
        shutil.copytree(EMBEDDINGS_DIR, backup_dir / "embeddings")
    
    logger.info(f"Backup created at {backup_dir}")
```

---

## 10. Troubleshooting

### 10.1 Common Issues

**Issue: App fails to load on Streamlit Cloud**

- Check logs in Streamlit dashboard
- Verify all dependencies are in `requirements.txt`
- Ensure Python version compatibility
- Check for missing environment variables

**Issue: Groq API errors**

- Verify API key is correctly set in secrets
- Check API key has sufficient credits
- Verify model name is correct
- Check Groq service status

**Issue: Data not persisting**

- Streamlit Cloud file system is ephemeral
- Implement external storage solution
- Add export/import functionality
- Consider database backend

**Issue: Memory errors**

- Reduce batch sizes for embedding generation
- Implement caching strategically
- Use Streamlit's `@st.cache_data` appropriately
- Consider upgrading to paid tier for more resources

**Issue: Slow performance**

- Optimize database queries
- Implement lazy loading
- Use efficient data structures
- Consider CDN for static assets

### 10.2 Debug Mode

Enable debug mode locally:

```bash
streamlit run app.py --logger.level=debug
```

### 10.3 Getting Help

- **Streamlit Docs**: [docs.streamlit.io](https://docs.streamlit.io)
- **Streamlit Community**: [discuss.streamlit.io](https://discuss.streamlit.io)
- **Groq Docs**: [console.groq.com/docs](https://console.groq.com/docs)
- **Project Issues**: Check GitHub issues

---

## Appendix A: Quick Start Deployment Checklist

- [ ] Groq API key obtained
- [ ] Repository pushed to GitHub
- [ ] `.env.example` updated (no real keys)
- [ ] `requirements.txt` complete
- [ ] `.streamlit/config.toml` created
- [ ] Local testing completed
- [ ] Streamlit Cloud app created
- [ ] Secrets configured in Streamlit Cloud
- [ ] Deployment verified
- [ ] Monitoring enabled
- [ ] Backup strategy implemented

---

## Appendix B: Cost Estimates

### Streamlit Cloud

| Tier | Cost | Resources | Suitable For |
|---|---|---|---|
| Free | $0 | Shared resources | Development, demos |
| Pro | $20/month | Dedicated resources | Production apps |
| Team | $60/month | Multiple apps | Teams |

### Groq API

- **Free Tier**: Check current pricing at [groq.com](https://groq.com)
- **Pay-as-you-go**: Typically $0.01-$0.10 per 1M tokens
- **Estimate**: 1000 queries/day ≈ $10-50/month

### Cloud Storage (if needed)

- **AWS S3**: $0.023/GB/month
- **Google Cloud Storage**: $0.026/GB/month
- **Estimate**: 10GB data ≈ $0.25/month

---

## Appendix C: Post-Deployment Tasks

1. **Set up monitoring** (Uptime, error tracking)
2. **Configure backups** (Automated daily/weekly)
3. **Set up alerts** (API failures, high error rates)
4. **Document procedures** (Disaster recovery, scaling)
5. **Plan for scaling** (Load balancing, database migration)
6. **Gather user feedback** (UX improvements, feature requests)
7. **Regular updates** (Dependency updates, security patches)

---

**End of Deployment Plan**
