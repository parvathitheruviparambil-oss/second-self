# SecondSelf - Deployment Guide

Quick deployment instructions for the SecondSelf knowledge graph application.

## Quick Start: Streamlit Cloud

### Prerequisites
- Groq API key from [console.groq.com](https://console.groq.com)
- GitHub account
- Project code pushed to GitHub

### Steps

1. **Configure Secrets in Streamlit Cloud**
   - Deploy your app at [share.streamlit.io](https://share.streamlit.io)
   - In your app settings, add these secrets:
   ```toml
   GROQ_API_KEY="your_actual_groq_api_key"
   GROQ_MODEL="llama-3.3-70b-versatile"
   EMBEDDING_MODEL="all-MiniLM-L6-v2"
   LINK_THRESHOLD="0.75"
   RAG_TOP_K="5"
   ```

2. **Deploy**
   - Connect your GitHub repository
   - Select `app.py` as the main file
   - Click "Deploy"

3. **Important: Data Persistence**
   - Streamlit Cloud's file system is ephemeral
   - Use the "Export Data" feature in the sidebar to backup your data regularly
   - Import data using the "Import Data" feature when needed

## Alternative: Docker Deployment

### Local Development with Docker

1. **Set up environment**
   ```bash
   cp .env.docker.example .env
   # Edit .env with your Groq API key
   ```

2. **Build and run**
   ```bash
   docker-compose up -d
   ```

3. **Access the app**
   - Open http://localhost:8501

### Production Docker Deployment

1. **Push to registry**
   ```bash
   docker build -t your-registry/secondself:latest .
   docker push your-registry/secondself:latest
   ```

2. **Deploy on your server**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

## Data Backup Strategy

### For Streamlit Cloud
- Regularly export data using the "Export Data" button in the sidebar
- Store backups locally or in cloud storage
- Import data when redeploying or after resets

### For Docker/Self-Hosted
- Data persists in mounted volumes
- Set up automated backups of the volumes
- Use the export/import feature for additional safety

## Troubleshooting

### App won't load on Streamlit Cloud
- Check logs in Streamlit dashboard
- Verify all dependencies are in `requirements.txt`
- Ensure secrets are configured correctly

### Groq API errors
- Verify API key is valid
- Check API key has sufficient credits
- Ensure model name is correct

### Data not persisting (Streamlit Cloud)
- This is expected behavior - use export/import
- Consider self-hosting for persistent storage

### Memory errors
- Reduce batch sizes in processing
- Clear cache regularly
- Consider upgrading to paid tier

## Support

For detailed deployment information, see [docs/deployment-plan.md](docs/deployment-plan.md)

## Security Notes

- Never commit `.env` or `.streamlit/secrets.toml` to version control
- Rotate API keys regularly
- Monitor usage on Groq console
- Keep dependencies updated
