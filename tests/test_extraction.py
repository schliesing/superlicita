from app.services.extraction import extract_document


def test_extract_plain_text():
    result = extract_document("Linha 1\n\n\nLinha 2".encode(), "text/plain")
    assert len(result.pages) == 1
    assert result.pages[0].text == "Linha 1\n\nLinha 2"

