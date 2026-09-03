from app.services.chunking import chunk_document
from app.services.extraction import ExtractedDocument, ExtractedPage


def test_chunking_preserves_page_reference():
    extracted = ExtractedDocument(
        pages=[
            ExtractedPage(1, "1. OBJETO\n" + "Descrição do objeto. " * 250),
            ExtractedPage(2, "2. FUNDAMENTAÇÃO\n" + "Lei e justificativa. " * 250),
        ],
        metadata={},
    )
    chunks = chunk_document(extracted, target_chars=1200, overlap_chars=120)
    assert len(chunks) > 2
    assert chunks[0].page_start == 1
    assert chunks[-1].page_end == 2
    assert any(chunk.heading and "OBJETO" in chunk.heading for chunk in chunks)

