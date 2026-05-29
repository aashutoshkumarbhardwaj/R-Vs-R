# Resume RAG API - Deployment Ready

A production-grade Retrieval-Augmented Generation (RAG) application for semantic search and analysis of resume documents using LangChain, ChromaDB, and FastAPI.

## Features

- 📄 **PDF Processing**: Load and parse multiple PDF resumes
- 🔍 **Semantic Search**: Vector-based document retrieval using sentence transformers
- 🎯 **Reranking**: Cross-encoder reranking for improved relevance
- 🌐 **REST API**: FastAPI-based REST endpoints for easy integration
- 🏥 **Health Checks**: Built-in health check endpoint
- 🐳 **Docker Ready**: Containerized deployment with docker-compose
- ⚙️ **Configuration**: Environment-based configuration management
- 📊 **Observability**: Optional LangSmith integration for tracing

## Architecture

```
PDFs → PDF Loader → Text Splitter → Embeddings (BGE) → ChromaDB Vector Store
                                                               ↓
Query → Embedding → Vector Search → Reranking (Cross-Encoder) → Results
```

### Components

- **Embedding Model**: `BAAI/bge-large-en-v1.5` (1024-dim vectors)
- **Reranker**: `BAAI/bge-reranker-large` (Cross-encoder for ranking)
- **Vector Store**: ChromaDB (persistent storage)
- **Web Framework**: FastAPI
- **Document Processing**: LangChain, PyPDF

## Installation

### Prerequisites

- Python 3.13+
- Docker & Docker Compose (for containerized deployment)
- 4GB+ RAM (for embedding models)
- 2GB+ disk space (for models and vector store)

### Local Development

1. **Clone and Setup**
```bash
cd /Users/aashutoshkumarbhardwaj/langchain_project
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install Dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure Environment**
```bash
cp .env.example .env
# Edit .env with your settings
```

4. **Add PDFs**
```bash
# Place your PDF resumes in:
mkdir -p data/pdf
# Copy PDF files to data/pdf/
```

5. **Run Locally**
```bash
python main.py
```

The API will be available at `http://localhost:8000`

## Docker Deployment

### Using Docker Compose (Recommended)

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f resume-rag-api

# Stop
docker-compose down
```

### Manual Docker Build

```bash
# Build image
docker build -t resume-rag-api:latest .

# Run container
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/data/pdf:/app/data/pdf:ro \
  -v $(pwd)/data/vector_store:/app/data/vector_store \
  --name resume-rag-api \
  resume-rag-api:latest
```

## API Documentation

### Endpoints

#### 1. Health Check
```bash
GET /health
```
**Response:**
```json
{
  "status": "healthy",
  "message": "Resume RAG API is running"
}
```

#### 2. Initialize Vector Store
```bash
POST /initialize
```
Loads PDFs from `data/pdf/` and populates the vector store.

**Response:**
```json
{
  "status": "success",
  "message": "Vector store initialized with 150 chunks"
}
```

#### 3. Query Resumes
```bash
POST /ask
Content-Type: application/json

{
  "question": "What is your experience?",
  "top_k": 5
}
```

**Response:**
```json
{
  "answer": "Based on the resumes, here are the most relevant sections...",
  "sources_count": 3
}
```

#### 4. Get Statistics
```bash
GET /stats
```
**Response:**
```json
{
  "total_documents": 150,
  "collection_name": "document_embeddings",
  "vector_store_path": "/app/data/vector_store"
}
```

### Interactive Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Configuration

Environment variables in `.env`:

```env
# Paths
PDF_DIR=./data/pdf
VECTOR_STORE_DIR=./data/vector_store

# Models
EMBEDDING_MODEL=BAAI/bge-large-en-v1.5
RERANKER_MODEL=BAAI/bge-reranker-large

# Retrieval
TOP_K=5                          # Results to return
INITIAL_RETRIEVAL_K=15           # Initial candidates before reranking

# Server
HOST=0.0.0.0
PORT=8000
DEBUG=false

# Optional: Observability
LANGCHAIN_TRACING_V2=false
LANGCHAIN_PROJECT=Resume-RAG
```

## Deployment Checklist

- [ ] **Environment**: Create `.env` file with production settings
- [ ] **PDFs**: Place resume PDFs in `data/pdf/` directory
- [ ] **Dependencies**: Install all requirements
- [ ] **Vector Store**: Initialize via `/initialize` endpoint
- [ ] **Testing**: Test via `/ask` endpoint
- [ ] **Health**: Verify `/health` endpoint responds
- [ ] **Security**: Set `DEBUG=false` in production
- [ ] **Logging**: Configure log aggregation
- [ ] **Monitoring**: Set up monitoring for API endpoints
- [ ] **Backup**: Regular backups of vector store (`data/vector_store/`)

## Performance Optimization

### Tuning Parameters

1. **Retrieval Quality**
   - Increase `INITIAL_RETRIEVAL_K` for broader search
   - Adjust `TOP_K` based on use case

2. **Speed**
   - Use smaller embedding model for speed: `sentence-transformers/all-MiniLM-L6-v2`
   - Reduce chunk size for faster retrieval

3. **Memory**
   - Use CPU-only embeddings or smaller models
   - Implement pagination for large result sets

### Scaling

- **Horizontal**: Deploy multiple instances with shared vector store
- **Vector Store**: Use remote ChromaDB server for better scalability
- **Caching**: Implement result caching for common queries

## Development

### Running Tests (if added)
```bash
pytest tests/
```

### Code Quality
```bash
# Linting
pylint main.py

# Type checking
mypy main.py

# Formatting
black main.py
```

## Troubleshooting

### Issue: "No PDF files found"
- Ensure PDFs are in `./data/pdf/` directory
- Check file permissions
- Verify PDF format compatibility

### Issue: "Memory error" during embedding
- Reduce batch size
- Use smaller embedding model
- Increase available system memory

### Issue: Slow query response
- Increase `INITIAL_RETRIEVAL_K`
- Consider using faster embedding model
- Check vector store size with `/stats`

### Issue: Vector store not persisting
- Check `VECTOR_STORE_DIR` permissions
- Ensure mounted volume in Docker
- Verify disk space availability

## Deployment Platforms

### AWS

```bash
# Using ECR
aws ecr get-login-password --region us-east-1 | docker login ...
docker tag resume-rag-api:latest <account>.dkr.ecr.us-east-1.amazonaws.com/resume-rag:latest
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/resume-rag:latest

# Deploy to ECS/AppRunner
```

### Google Cloud Run

```bash
gcloud run deploy resume-rag-api \
  --source . \
  --platform managed \
  --region us-central1 \
  --memory 4Gi \
  --cpu 2
```

### Heroku

```bash
heroku login
heroku create resume-rag-api
git push heroku main
```

## Security Considerations

1. **API Authentication**: Add API key validation for production
2. **HTTPS**: Use HTTPS in production
3. **CORS**: Configure CORS appropriately
4. **Input Validation**: Already implemented via Pydantic
5. **Rate Limiting**: Consider adding rate limiting middleware
6. **Logging**: Sanitize logs to avoid exposing sensitive data

## License

MIT

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Support

For issues and questions:
1. Check troubleshooting section
2. Review logs with `docker-compose logs`
3. Check vector store stats via `/stats` endpoint
4. Verify configuration with `.env` file

---

**Last Updated**: 2026-05-29
**Status**: ✅ Deployment Ready
