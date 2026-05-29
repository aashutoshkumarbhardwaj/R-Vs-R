import os
import shutil
from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from main import EmbeddingManager, VectorStore


PDF_DIR = "./data/pdf"
VECTOR_STORE_DIR = "./data/vector_store"


def build_vector_store():
    print("=" * 50)
    print("Building Vector Database")
    print("=" * 50)

    # Remove old vector store
    if os.path.exists(VECTOR_STORE_DIR):
        print("Removing old vector store...")
        shutil.rmtree(VECTOR_STORE_DIR)

    os.makedirs(VECTOR_STORE_DIR, exist_ok=True)

    # Load PDFs
    print("Loading PDFs...")

    loader = DirectoryLoader(
        PDF_DIR,
        glob="*.pdf",
        loader_cls=PyPDFLoader,
        show_progress=True
    )

    documents = loader.load()

    print(f"Loaded {len(documents)} pages")

    if not documents:
        raise ValueError("No PDFs found")

    # Chunk documents
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=300,
        chunk_overlap=50,
        length_function=len,
    )

    chunks = splitter.split_documents(documents)

    print(f"Created {len(chunks)} chunks")

    # Embedding model
    embedding_manager = EmbeddingManager()

    print("Generating embeddings...")

    embeddings = embedding_manager.generate_embeddings(chunks)

    print(f"Generated {len(embeddings)} embeddings")

    # Store in Chroma
    vector_store = VectorStore(
        collection_name="document_embeddings",
        persist_directory=VECTOR_STORE_DIR
    )

    vector_store.add_documents(
        chunks,
        embeddings
    )

    print("=" * 50)
    print("Vector Database Built Successfully")
    print("=" * 50)

    print(f"Chunks Stored: {len(chunks)}")
    print(f"Location: {VECTOR_STORE_DIR}")


if __name__ == "__main__":
    build_vector_store()