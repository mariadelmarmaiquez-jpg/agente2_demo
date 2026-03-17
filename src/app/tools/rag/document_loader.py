"""PDF document loading and chunking"""

import os
from pathlib import Path
from typing import List
import pypdf
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def load_documents(documents_dir: str = "data/documents") -> List[Document]:
    """
    Load and chunk PDF documents from the specified directory.

    Args:
        documents_dir: Path to directory containing PDF files

    Returns:
        List of Document objects with text chunks and metadata

    Raises:
        FileNotFoundError: If documents directory doesn't exist
        ValueError: If no PDF files found in directory
    """
    # Get absolute path
    base_dir = Path(__file__).resolve().parent.parent.parent.parent.parent
    docs_path = base_dir / documents_dir

    if not docs_path.exists():
        raise FileNotFoundError(
            f"Documents directory not found: {docs_path}\n"
            f"Please create it and add PDF files."
        )

    # Find all PDF files recursively
    pdf_files = list(docs_path.rglob("*.pdf"))

    if not pdf_files:
        raise ValueError(
            f"No PDF files found in {docs_path}\n"
            f"Please add PDF documents to search."
        )

    # Load documents
    documents = []
    for pdf_path in pdf_files:
        try:
            # Extract text from PDF
            reader = pypdf.PdfReader(str(pdf_path))

            for page_num, page in enumerate(reader.pages, start=1):
                text = page.extract_text()

                if text.strip():  # Only add non-empty pages
                    doc = Document(
                        page_content=text,
                        metadata={
                            "source": str(pdf_path.relative_to(base_dir)),
                            "filename": pdf_path.name,
                            "page": page_num,
                            "total_pages": len(reader.pages)
                        }
                    )
                    documents.append(doc)

        except Exception as e:
            print(f"Warning: Failed to load {pdf_path.name}: {str(e)}")
            continue

    if not documents:
        raise ValueError("No readable content found in PDF files")

    # Chunk documents
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        is_separator_regex=False,
    )

    chunked_docs = text_splitter.split_documents(documents)

    print(f"Loaded {len(pdf_files)} PDF files with {len(chunked_docs)} chunks")

    return chunked_docs
