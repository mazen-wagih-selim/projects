"""Load every PDF in the data folder with LangChain and attach source metadata."""

from __future__ import annotations

from pathlib import Path

from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core.documents import Document


def list_pdfs(data_dir: str | Path) -> list[Path]:
    folder = Path(data_dir)
    if not folder.exists():
        raise FileNotFoundError(f"Data folder not found: {folder}")
    pdfs = sorted(folder.glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"No PDF files found in {folder}")
    return pdfs


def load_pdf(pdf_path: str | Path) -> list[Document]:
    path = Path(pdf_path)
    loader = PyMuPDFLoader(str(path))
    pages = loader.load()
    documents: list[Document] = []
    for page in pages:
        source_path = str(Path(page.metadata.get("source", path)).resolve())
        page_number = int(page.metadata.get("page", 0))
        page.metadata.update(
            {
                "source": source_path,
                "filename": path.name,
                "page": page_number,
                "page_label": page_number + 1,
                "file_stem": path.stem,
                "loader": "PyMuPDFLoader",
            }
        )
        documents.append(page)
    return documents
