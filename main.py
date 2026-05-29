"""
Production-ready RAG Application for Resume Analysis using LangChain.
This application loads PDFs, creates embeddings, and provides a REST API for querying resume data.
"""

import os
import logging
import numpy as np
import uuid
import sys
from typing import List, Dict, Any, Tuple
from pathlib import Path

# LangChain & NLP imports
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from sentence_transformers import SentenceTransformer, CrossEncoder

# Vector DB
import chromadb

# FastAPI
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Configuration
# ============================================================================

class Config:
    """Application configuration."""
    
    # Paths
    PDF_DIR = os.getenv("PDF_DIR", "./data/pdf")
    VECTOR_STORE_DIR = os.getenv("VECTOR_STORE_DIR", "./data/vector_store")
    
    # Model configuration
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    RERANKER_MODEL = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
    
    # Retrieval parameters
    TOP_K = int(os.getenv("TOP_K", "5"))
    INITIAL_RETRIEVAL_K = int(os.getenv("INITIAL_RETRIEVAL_K", "15"))
    
    # FastAPI
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8002"))
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    
    # LangSmith
    LANGCHAIN_TRACING = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
    LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT", "Resume-RAG")


# ============================================================================
# Core Classes
# ============================================================================

class EmbeddingManager:
    """Manages the creation of embeddings for documents using a specified model."""
    
    def __init__(self, model_name: str = Config.EMBEDDING_MODEL):
        self.model_name = model_name
        self.model = None
        self.dimension = None
        self._load_model()
    
    def _load_model(self):
        """Load the embedding model."""
        logger.info(f"Loading Embedding Model: {self.model_name}...")
        self.model = SentenceTransformer(self.model_name)
        self.dimension = self.model.get_embedding_dimension()
        logger.info(f"Model loaded. Dimension: {self.dimension}")
    
    def generate_embeddings(self, documents: List[Document]) -> np.ndarray:
        """Generate embeddings for a list of documents."""
        texts = [doc.page_content for doc in documents]
        return self.model.encode(texts, show_progress_bar=True)


class VectorStore:
    """Manage document embeddings in a ChromaDB vector store."""
    
    def __init__(
        self,
        collection_name: str = "document_embeddings",
        persist_directory: str | None = None
    ):
        if persist_directory is None:
            persist_directory = os.path.abspath(
                os.path.join(os.getcwd(), Config.VECTOR_STORE_DIR)
            )
        
        self.persist_directory = persist_directory
        os.makedirs(self.persist_directory, exist_ok=True)
        
        self.client = chromadb.PersistentClient(path=self.persist_directory)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={
                "description": "Document embeddings for retrieval-augmented generation."
            },
        )
        logger.info(f"Vector store initialized at {self.persist_directory}")
    
    def add_documents(self, documents: List[Document], embeddings: np.ndarray):
        """Add documents and their embeddings to the vector store."""
        if len(documents) != len(embeddings):
            raise ValueError(
                "The number of documents and embeddings must be the same."
            )
        
        ids = [str(uuid.uuid4()) for _ in documents]
        metadatas = [doc.metadata for doc in documents]
        documents_text = [doc.page_content for doc in documents]
        
        self.collection.add(
            ids=ids,
            embeddings=embeddings.tolist(),
            metadatas=metadatas,
            documents=documents_text
        )
        logger.info(
            f"Successfully added {len(documents)} document sections to vector store."
        )
    
    def query(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        where: Dict[str, Any] | None = None
    ) -> Dict[str, Any]:
        """Query the vector store."""
        query_params = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
            "include": ["documents", "metadatas"]
        }
        if where:
            query_params["where"] = where
        
        return self.collection.query(**query_params)


# ============================================================================
# Retrieval Functions
# ============================================================================

def retrieve(
    query: str,
    vector_store: VectorStore,
    embedding_manager: EmbeddingManager,
    reranker_model: CrossEncoder,
    top_k: int = 5,
    initial_retrieval_k: int = 15,
    where: Dict[str, Any] | None = None
) -> List[Document]:
    """
    Retrieves and reranks relevant documents from the vector store based on a query.
    
    Args:
        query: The input query.
        vector_store: The vector store instance.
        embedding_manager: Manager to generate query embeddings.
        reranker_model: The CrossEncoder model for reranking.
        top_k: Number of top relevant documents to return after reranking.
        initial_retrieval_k: Number of documents to retrieve initially before reranking.
        where: Optional metadata filter for initial retrieval.
    
    Returns:
        List of Document objects after reranking.
    """
    # 1. Initial Semantic Search
    query_embedding = embedding_manager.model.encode([query])[0].tolist()
    results = vector_store.query(query_embedding, n_results=initial_retrieval_k, where=where)
    
    if not results['documents'][0]:
        return []
    
    # Prepare candidates for reranking
    candidates = []
    for doc_content, metadata in zip(
        results['documents'][0], results['metadatas'][0]
    ):
        candidates.append(Document(page_content=doc_content, metadata=metadata))
    
    # 2. Reranking for Precision
    if not candidates:
        return []
    
    pairs = [[query, doc.page_content] for doc in candidates]
    if reranker_model is not None:
        scores = reranker_model.predict(pairs)
    else:   
        scores = [0] * len(candidates)

    # Combine documents with their reranker scores
    scored_documents = sorted(
        zip(candidates, scores), key=lambda x: x[1], reverse=True
    )
    
    return [doc for doc, score in scored_documents[:top_k]]


def ask_resume(
    query: str,
    vector_store: VectorStore,
    embedding_manager: EmbeddingManager,
    reranker_model: CrossEncoder,
    top_k: int = 3,
    where: Dict[str, Any] | None = None
) -> str:
    """
    Ask a question and retrieve relevant resume sections.
    
    Args:
        query: The user's question.
        vector_store: The ChromaDB vector store instance.
        embedding_manager: The manager for generating query embeddings.
        reranker_model: The BAAI CrossEncoder reranker model.
        top_k: Number of top results to return.
        where: Optional metadata filter for initial retrieval.
    
    Returns:
        Formatted string containing the most relevant sections from the resumes.
    """
    results = retrieve(
        query=query,
        vector_store=vector_store,
        embedding_manager=embedding_manager,
        reranker_model=reranker_model,
        top_k=top_k,
        where=where
    )
    
    if not results:
        return "I'm sorry, I couldn't find any relevant information in the resumes provided."
    
    # Format the reranked results into a readable answer
    formatted_results = []
    for i, doc in enumerate(results, 1):
        source = os.path.basename(doc.metadata.get('source', 'Unknown Source'))
        section = doc.metadata.get('section', 'General')
        content = doc.page_content.strip()
        formatted_results.append(
            f"--- Result {i} (Source: {source} | Section: {section}) ---\n{content}"
        )
    
    final_response = (
        f"Based on the resumes, here are the most relevant sections for: '{query}'\n\n"
        + "\n\n".join(formatted_results)
    )
    return final_response


# ============================================================================
# Data Loading
# ============================================================================

def load_pdfs(pdf_dir: str) -> List[Document]:
    """Load all PDF documents from a directory."""
    if not os.path.exists(pdf_dir):
        logger.warning(f"PDF directory '{pdf_dir}' does not exist.")
        return []
    
    pdf_files = [f for f in os.listdir(pdf_dir) if f.lower().endswith(".pdf")]
    if not pdf_files:
        logger.warning(f"No PDF files found in '{pdf_dir}'.")
        return []
    
    logger.info(f"Loading {len(pdf_files)} PDF files from {pdf_dir}...")
    loader = DirectoryLoader(
        pdf_dir, glob="*.pdf", loader_cls=PyPDFLoader, show_progress=True
    )
    documents = loader.load()
    logger.info(f"Loaded {len(documents)} pages from PDFs.")
    return documents


def chunk_documents(
    documents: List[Document],
    chunk_size: int = 300,
    chunk_overlap: int = 50
) -> List[Document]:
    """Split documents into chunks."""
    if not documents:
        return []
    
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        is_separator_regex=False,
    )
    
    chunked_docs = splitter.split_documents(documents)
    logger.info(f"Split {len(documents)} documents into {len(chunked_docs)} chunks.")
    return chunked_docs


def initialize_vector_store(
    pdf_dir: str,
    embedding_manager: EmbeddingManager,
    vector_store: VectorStore,
    force_reload: bool = False
) -> List[Document]:
    """Initialize the vector store with PDF documents."""
    # Load and chunk PDFs
    documents = load_pdfs(pdf_dir)
    if not documents:
        logger.warning("No documents loaded. Vector store may be empty.")
        return []
    
    chunked_docs = chunk_documents(documents)
    
    if not chunked_docs:
        logger.warning("No chunked documents created.")
        return []
    
    # Generate embeddings and add to vector store
    logger.info(f"Generating embeddings for {len(chunked_docs)} chunks...")
    embeddings = embedding_manager.generate_embeddings(chunked_docs)
    vector_store.add_documents(chunked_docs, embeddings)
    
    return chunked_docs


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="Resume RAG API",
    description="REST API for querying resume data using RAG",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Pydantic Models
# ============================================================================

class QueryRequest(BaseModel):
    """Request model for resume queries."""
    question: str = Field(..., min_length=1, description="The question to ask")
    top_k: int = Field(5, ge=1, le=20, description="Number of results to return")


class QueryResponse(BaseModel):
    """Response model for resume queries."""
    answer: str = Field(..., description="The answer based on resume content")
    sources_count: int = Field(..., description="Number of sources used")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    message: str


# ============================================================================
# Global Components (Lazy Loading)
# ============================================================================

_embedding_manager = None
_vector_store = None
_reranker_model = None


def get_embedding_manager() -> EmbeddingManager:
    """Get or create embedding manager."""
    global _embedding_manager
    if _embedding_manager is None:
        _embedding_manager = EmbeddingManager()
    return _embedding_manager



def get_vector_store() -> VectorStore:
    """Get or create vector store."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore(persist_directory=Config.VECTOR_STORE_DIR)
    return _vector_store


def get_reranker_model() -> CrossEncoder:
    # """Get or create reranker model."""
    # global _reranker_model
    # if _reranker_model is None:
    #     logger.info(f"Loading Reranker model: {Config.RERANKER_MODEL}...")
    #     _reranker_model = CrossEncoder(Config.RERANKER_MODEL)
    #     logger.info("Reranker model loaded successfully.")
    # return _reranker_model
    return None


# ============================================================================
# API Endpoints
# ============================================================================
@app.get("/")
async def root():
    return {"message": "API Running"}


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        message="Resume RAG API is running"
    )


@app.post("/ask", response_model=QueryResponse)
async def ask_question(request: QueryRequest) -> QueryResponse:
    """
    Ask a question about the resumes.
    
    Args:
        request: QueryRequest with question and optional top_k
    
    Returns:
        QueryResponse with answer and source count
    """
    try:
        embedding_manager = get_embedding_manager()
        vector_store = get_vector_store()
        reranker_model = get_reranker_model()
        
        answer = ask_resume(
            query=request.question,
            vector_store=vector_store,
            embedding_manager=embedding_manager,
            reranker_model=reranker_model,
            top_k=request.top_k
        )
        
        # Count sources in the answer (simple heuristic)
        sources_count = answer.count("Result")
        
        return QueryResponse(answer=answer, sources_count=sources_count)
    
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )


@app.post("/initialize")
async def initialize_data() -> Dict[str, str]:
    """
    Initialize the vector store with PDF data.
    This endpoint should be called once during deployment.
    """
    try:
        embedding_manager = get_embedding_manager()
        vector_store = get_vector_store()
        
        chunked_docs = initialize_vector_store(
            pdf_dir=Config.PDF_DIR,
            embedding_manager=embedding_manager,
            vector_store=vector_store
        )
        
        return {
            "status": "success",
            "message": f"Vector store initialized with {len(chunked_docs)} chunks"
        }
    
    except Exception as e:
        logger.error(f"Error initializing data: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error initializing data: {str(e)}"
        )


@app.get("/stats")
async def get_stats() -> Dict[str, Any]:
    """Get statistics about the vector store."""
    try:
        vector_store = get_vector_store()
        collection = vector_store.collection
        
        return {
            "total_documents": collection.count(),
            "collection_name": collection.name,
            "vector_store_path": vector_store.persist_directory
        }
    
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Application Startup/Shutdown
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize components on startup."""
    logger.info("Starting Resume RAG API...")
    logger.info(f"Configuration: PDF_DIR={Config.PDF_DIR}, "
                f"VECTOR_STORE_DIR={Config.VECTOR_STORE_DIR}")
    
    # Pre-load models
    try:
        
        get_vector_store()
        logger.info("All components initialized successfully")
    except Exception as e:
        logger.error(f"Error during startup: {str(e)}")
        raise


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    # Configure LangSmith if enabled
    if Config.LANGCHAIN_TRACING:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_PROJECT"] = Config.LANGCHAIN_PROJECT
        logger.info(f"LangSmith tracing enabled for project: {Config.LANGCHAIN_PROJECT}")
    
    # Run the application
    uvicorn.run(
        "main:app",
        host=Config.HOST,
        port=Config.PORT,
        reload=Config.DEBUG,
        log_level="info"
    )