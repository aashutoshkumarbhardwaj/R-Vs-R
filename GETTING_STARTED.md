# 🚀 Getting Started - Deployment Guide

## Welcome to Resume RAG API Deployment!

Your application is **100% production-ready**. Follow this guide to deploy in less than 10 minutes.

---

## 📋 Prerequisites Check

Before starting, you should have:

- ✅ Python 3.13+ (check: `python --version`)
- ✅ Docker & Docker Compose (optional but recommended)
- ✅ 4GB+ RAM on your system
- ✅ 2GB+ free disk space
- ✅ PDF files to analyze (resume/document files)

**Not ready?** No problem! This setup works without Docker too.

---

## ⚡ Ultra-Quick Start (2 minutes)

### Option A: Automated Setup (Easiest)
```bash
# Make script executable
chmod +x quick-start.sh

# Run automated setup
./quick-start.sh

# Follow the prompts
```

### Option B: Manual Setup
```bash
# 1. Setup Python environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Setup configuration
cp .env.example .env

# 4. Create data directory
mkdir -p data/pdf

# 5. Copy your PDFs here
cp your_resumes.pdf data/pdf/

# 6. Run the app
python main.py

# API is now at: http://localhost:8000
```

---

## 🐳 Docker Deployment (3 minutes)

### With Docker Compose (Recommended)
```bash
# Copy environment file
cp .env.example .env

# Create data directory
mkdir -p data/pdf

# Copy your PDFs
cp your_resumes.pdf data/pdf/

# Start everything
docker-compose up -d

# Initialize vector store
sleep 10  # Wait for container to be ready
curl -X POST http://localhost:8000/initialize

# Test the API
curl http://localhost:8000/health

# View logs
docker-compose logs -f
```

### Manual Docker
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

# Initialize
curl -X POST http://localhost:8000/initialize
```

---

## ☁️ Cloud Deployment (Choose One)

### Google Cloud Run (5 minutes)
```bash
# 1. Setup gcloud CLI
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# 2. Deploy
gcloud run deploy resume-rag-api \
  --source . \
  --platform managed \
  --region us-central1 \
  --memory 4Gi \
  --cpu 2 \
  --allow-unauthenticated

# 3. Initialize (copy the URL from output above)
curl -X POST https://YOUR_SERVICE_URL/initialize

# 4. Get URL for accessing
gcloud run services describe resume-rag-api
```

### AWS ECS/Fargate (10 minutes)
```bash
# See DEPLOYMENT.md for step-by-step AWS setup
# Quick summary:
# 1. Create ECR repository
# 2. Push Docker image
# 3. Create ECS task definition
# 4. Launch Fargate service
```

### Kubernetes (10 minutes)
```bash
# 1. Create namespace
kubectl create namespace resume-rag

# 2. Deploy
kubectl apply -f k8s-deployment.yaml

# 3. Check status
kubectl get pods -n resume-rag

# 4. Port forward (for testing)
kubectl port-forward -n resume-rag svc/resume-rag-api 8000:80

# 5. Initialize
curl -X POST http://localhost:8000/initialize
```

### Heroku (5 minutes)
```bash
# 1. Login
heroku login

# 2. Create app
heroku create your-app-name

# 3. Push code
git push heroku main

# 4. View logs
heroku logs --tail

# 5. Initialize
heroku run curl -X POST http://localhost:8000/initialize
```

---

## ✅ Verification Steps

After deployment, verify everything works:

```bash
# 1. Health check
curl http://localhost:8000/health
# Expected: {"status": "healthy", "message": "..."}

# 2. Initialize vector store (if not done yet)
curl -X POST http://localhost:8000/initialize
# Expected: {"status": "success", ...}

# 3. Check statistics
curl http://localhost:8000/stats
# Expected: {"total_documents": N, ...}

# 4. Test a query
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is your experience?", "top_k": 5}'
# Expected: {"answer": "Based on resumes...", ...}

# 5. Access documentation
# Open in browser: http://localhost:8000/docs
```

---

## 📊 API Endpoints

### Health Check
```bash
GET /health
```

### Query Resumes
```bash
POST /ask
Content-Type: application/json

{
  "question": "What skills do you have?",
  "top_k": 5
}
```

### Initialize Vector Store
```bash
POST /initialize
```
Loads PDFs and creates embeddings. Run once after adding PDFs.

### Get Statistics
```bash
GET /stats
```

### Auto-Documentation
```
Visit: http://localhost:8000/docs
```

---

## 🔧 Configuration

Create `.env` file with your settings:

```env
# Data paths
PDF_DIR=./data/pdf
VECTOR_STORE_DIR=./data/vector_store

# Models (optional - these are defaults)
EMBEDDING_MODEL=BAAI/bge-large-en-v1.5
RERANKER_MODEL=BAAI/bge-reranker-large

# Retrieval
TOP_K=5
INITIAL_RETRIEVAL_K=15

# Server
HOST=0.0.0.0
PORT=8000
DEBUG=false
```

---

## 📁 Project Structure

```
.
├── main.py                          # ⭐ Main application
├── requirements.txt                 # Dependencies
├── README.md                        # Overview
├── DEPLOYMENT.md                    # Detailed deployment guide
├── DEPLOYMENT_CHECKLIST.md          # Pre-flight checklist
├── DEPLOYMENT_READY.md              # Status summary
├── Dockerfile                       # Docker image
├── docker-compose.yml               # Docker orchestration
├── k8s-deployment.yaml              # Kubernetes config
├── ecs-task-definition.json         # AWS ECS config
├── .env.example                     # Configuration template
├── .gitignore                       # Git ignore rules
├── validate-deployment.py           # Validation script
├── quick-start.sh                   # Quick start script
├── data/
│   ├── pdf/                         # 📄 Your PDF files
│   └── vector_store/                # 🗄️ Vector database
└── notebook/                        # 📓 Jupyter notebooks (dev only)
```

---

## 🐛 Troubleshooting

### "No PDFs found"
```bash
# Make sure PDFs are in the right place
ls -la data/pdf/

# If empty, add PDFs:
cp your_document.pdf data/pdf/
```

### "Port 8000 already in use"
```bash
# Use a different port
PORT=8001 python main.py
# Or in .env: PORT=8001
```

### "Memory error"
```bash
# Your system needs 4GB+ RAM for models
# Check available memory:
free -h  # Linux/Mac
# Or use smaller model in .env
```

### "Slow responses"
```bash
# Check vector store size
curl http://localhost:8000/stats

# Common causes:
# 1. First query loads models (takes ~5s)
# 2. Large PDFs take time to chunk
# 3. Reranking adds ~1-2 seconds
```

### Container won't start
```bash
# Check logs
docker-compose logs resume-rag-api

# Common issues:
# - Missing PDFs in data/pdf/
# - Permission issues on data directories
# - Port already in use
```

See `DEPLOYMENT.md` for more solutions.

---

## 🚀 Next Steps

### For Development
1. Modify `main.py` if needed
2. Test locally: `python main.py`
3. Check API docs: http://localhost:8000/docs

### For Production
1. Run validation: `python validate-deployment.py`
2. Choose deployment platform (Docker/Cloud)
3. Follow platform-specific guide below
4. Setup monitoring and backups
5. Configure auto-scaling

### Customization Ideas
- Add authentication to API
- Implement caching for common queries
- Add rate limiting
- Custom embedding models
- Export to different formats (PDF, JSON)

---

## 📚 Documentation

- **Setup**: `README.md`
- **Deployment**: `DEPLOYMENT.md`
- **Checklist**: `DEPLOYMENT_CHECKLIST.md`
- **API Docs**: http://localhost:8000/docs (when running)
- **Validation**: `validate-deployment.py`

---

## ✨ Key Features

✅ **REST API** - Easy integration  
✅ **Semantic Search** - Find relevant content  
✅ **Reranking** - Accurate results  
✅ **Docker Ready** - One-command deployment  
✅ **Cloud Friendly** - GCP, AWS, Heroku, K8s  
✅ **Well Documented** - Clear setup guides  
✅ **Production Ready** - Error handling, logging  
✅ **Auto Documentation** - Swagger UI at /docs  

---

## 🆘 Need Help?

1. **Setup Issues**: Run `python validate-deployment.py`
2. **API Issues**: Check `http://localhost:8000/docs`
3. **Deployment**: See `DEPLOYMENT.md`
4. **Troubleshooting**: See Troubleshooting section above
5. **Code**: Check `main.py` for implementation details

---

## 📈 Performance Tips

- **First query takes longer** (models loading)
- **Add more PDFs** for better results
- **Adjust TOP_K** - Higher = slower but more results
- **Use smaller model** - Trade quality for speed
- **Scale horizontally** - Multiple instances with load balancer

---

## ✅ Deployment Checklist

Before going live:

- [ ] Run validation script: `python validate-deployment.py`
- [ ] Add your PDF files to `data/pdf/`
- [ ] Test locally: `python main.py`
- [ ] Test with Docker: `docker-compose up -d`
- [ ] Initialize: `curl -X POST http://localhost:8000/initialize`
- [ ] Verify queries work
- [ ] Set DEBUG=false in .env
- [ ] Choose deployment platform
- [ ] Deploy! 🎉
- [ ] Monitor and maintain

---

## 🎉 You're Ready!

**Your application is deployment-ready. Pick a deployment method above and go live in minutes!**

---

**Questions?** Check the documentation or review the code in `main.py`.

**Version**: 1.0.0  
**Last Updated**: 2026-05-29  
**Status**: ✅ Production Ready
