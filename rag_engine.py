import fitz  # pymupdf
import chromadb

client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection(name="hackathon_docs")


def add_pdf(file_bytes: bytes, filename: str) -> int:
    """Extracts text from a PDF page by page and stores chunks in ChromaDB."""
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    chunks, metadatas, ids = [], [], []

    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text").strip()
        if not text:
            continue

        # Split long pages into ~800-character chunks
        for idx, start in enumerate(range(0, len(text), 800)):
            chunk = text[start : start + 800].strip()
            if chunk:
                chunks.append(chunk)
                metadatas.append({"source": filename, "page": page_num})
                ids.append(f"{filename}_p{page_num}_c{idx}")

    if chunks:
        collection.upsert(documents=chunks, metadatas=metadatas, ids=ids)
    return len(chunks)


def query_docs(question: str, n_results: int = 3) -> tuple[str, list[str]]:
    """Searches stored PDFs and returns matching context + source citations."""
    if collection.count() == 0:
        return "", []

    results = collection.query(query_texts=[question], n_results=min(n_results, collection.count()))
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]

    context_parts = []
    citations = []
    for doc_text, meta in zip(docs, metas):
        cite = f"{meta['source']} (Page {meta['page']})"
        context_parts.append(f"[{cite}]\n{doc_text}")
        if cite not in citations:
            citations.append(cite)

    return "\n\n".join(context_parts), citations