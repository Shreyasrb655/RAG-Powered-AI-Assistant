from rag.documents import find_documents, split_document


def make_pdf(path, pages):
    """Write a small but valid PDF, one line of text per page."""
    count = len(pages)
    objects = ["<< /Type /Catalog /Pages 2 0 R >>"]
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(count))
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {count} >>")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    for i, text in enumerate(pages):
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET" if text else ""
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>"
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    body, offsets = "%PDF-1.4\n", []
    for number, text in enumerate(objects, start=1):
        offsets.append(len(body))
        body += f"{number} 0 obj\n{text}\nendobj\n"
    table = "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
    body += (
        f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n{table}"
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{len(body)}\n%%EOF"
    )
    path.write_bytes(body.encode("latin-1"))


def test_only_supported_files_are_found(folder):
    (folder / "sub").mkdir()
    for name in ["b.txt", "a.MD", "sub/c.md", "photo.png", ".hidden.txt", "~$open.txt"]:
        (folder / name).write_text("text", encoding="utf-8")
    names = [path.relative_to(folder).as_posix() for path in find_documents(folder)]
    assert sorted(names) == ["a.MD", "b.txt", "sub/c.md"]
    assert find_documents(folder / "missing") == []


def test_markdown_chunks_keep_their_heading(folder):
    path = folder / "a.md"
    path.write_text("# Cats\n\n## Food\n\nThey eat fish.\n\n## Sleep\n\nA lot.", encoding="utf-8")
    texts = [chunk.text for chunk in split_document(path, folder, 200, 20)]
    assert texts == ["Cats > Food\nThey eat fish.", "Cats > Sleep\nA lot."]


def test_long_text_is_split_with_no_words_lost(folder):
    path = folder / "long.txt"
    words = [f"word{i}" for i in range(300)]
    path.write_text(" ".join(words), encoding="utf-8")
    chunks = split_document(path, folder, 200, 40)
    assert len(chunks) > 5
    assert all(len(chunk.text) <= 200 for chunk in chunks)
    assert [chunk.position for chunk in chunks] == list(range(len(chunks)))
    assert {word for chunk in chunks for word in chunk.text.split()} == set(words)


def test_pdf_pages_are_numbered_and_blank_pages_skipped(folder):
    path = folder / "a.pdf"
    make_pdf(path, ["First page text", "", "Third page text"])
    chunks = split_document(path, folder, 200, 40)
    assert [(chunk.page, chunk.text) for chunk in chunks] == [
        (1, "First page text"),
        (3, "Third page text"),
    ]


def test_bad_files_are_skipped_with_a_warning(folder, caplog):
    (folder / "broken.pdf").write_bytes(b"this is not a pdf")
    (folder / "empty.txt").write_text("  \n", encoding="utf-8")
    make_pdf(folder / "scanned.pdf", [""])
    for name in ["broken.pdf", "empty.txt", "scanned.pdf"]:
        assert split_document(folder / name, folder, 200, 40) == []
        assert f"Skipped {name}" in caplog.text


def test_notepad_and_kannada_text(folder):
    path = folder / "notes.txt"
    path.write_text("ಮಂಡ್ಯ ಒಂದು ನಗರ", encoding="utf-8-sig")
    assert split_document(path, folder, 200, 40)[0].text == "ಮಂಡ್ಯ ಒಂದು ನಗರ"
