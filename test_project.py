from project import (
    count_by_category,
    format_preview,
    generate_summary,
    get_category,
    get_unique_path,
    organize_files,
    preview_organization,
    undo_last_organization,
)


def test_get_category():
    assert get_category("resume.pdf") == "PDFs"
    assert get_category("notes.txt") == "Documents"
    assert get_category("budget.xlsx") == "Spreadsheets"
    assert get_category("slides.pptx") == "Presentations"
    assert get_category("photo.JPG") == "Images"
    assert get_category("song.mp3") == "Audio"
    assert get_category("script.py") == "Code"
    assert get_category("installer.exe") == "Executables"
    assert get_category("unknown.xyz") == "Others"


def test_get_unique_path(tmp_path):
    original = tmp_path / "notes.txt"
    original.write_text("first file")

    unique = get_unique_path(original)

    assert unique == tmp_path / "notes_1.txt"
    assert not unique.exists()


def test_count_by_category():
    moved_files = [
        {"filename": "resume.pdf", "category": "PDFs"},
        {"filename": "book.pdf", "category": "PDFs"},
        {"filename": "photo.png", "category": "Images"},
    ]

    assert count_by_category(moved_files) == {"PDFs": 2, "Images": 1}


def test_generate_summary():
    moved_files = [
        {"filename": "resume.pdf", "category": "PDFs", "destination": "PDFs/resume.pdf"},
        {"filename": "notes.txt", "category": "Documents", "destination": "Documents/notes.txt"},
        {"filename": "photo.png", "category": "Images", "destination": "Images/photo.png"},
    ]

    summary = generate_summary(moved_files)

    assert "Clario Summary" in summary
    assert "Organization complete!" in summary
    assert "Total files organized: 3" in summary
    assert "- PDFs: 1" in summary
    assert "- Documents: 1" in summary
    assert "- Images: 1" in summary


def test_generate_summary_empty():
    assert generate_summary([]) == "No files were organized."


def test_format_preview():
    preview = [
        {"filename": "resume.pdf", "category": "PDFs"},
        {"filename": "photo.png", "category": "Images"},
    ]

    text = format_preview(preview)

    assert "Preview" in text
    assert "resume.pdf  ->  PDFs/" in text
    assert "photo.png  ->  Images/" in text


def test_format_preview_empty():
    assert format_preview([]) == "No files found to organize."


def test_preview_organization(tmp_path):
    (tmp_path / "resume.pdf").write_text("resume")
    (tmp_path / "image.png").write_text("image")
    (tmp_path / "Documents").mkdir()

    preview = preview_organization(tmp_path)

    assert {item["filename"] for item in preview} == {"resume.pdf", "image.png"}
    assert {item["category"] for item in preview} == {"PDFs", "Images"}


def test_organize_files(tmp_path):
    (tmp_path / "resume.pdf").write_text("resume")
    (tmp_path / "photo.jpg").write_text("photo")
    (tmp_path / "script.py").write_text("print('hello')")

    moved_files = organize_files(tmp_path)

    assert len(moved_files) == 3
    assert (tmp_path / "PDFs" / "resume.pdf").exists()
    assert (tmp_path / "Images" / "photo.jpg").exists()
    assert (tmp_path / "Code" / "script.py").exists()
    assert (tmp_path / ".clario_undo.json").exists()


def test_organize_files_renames_duplicate(tmp_path):
    (tmp_path / "report.pdf").write_text("new report")
    (tmp_path / "PDFs").mkdir()
    (tmp_path / "PDFs" / "report.pdf").write_text("old report")

    moved_files = organize_files(tmp_path)

    assert len(moved_files) == 1
    assert (tmp_path / "PDFs" / "report.pdf").read_text() == "old report"
    assert (tmp_path / "PDFs" / "report_1.pdf").read_text() == "new report"


def test_undo_last_organization(tmp_path):
    (tmp_path / "resume.pdf").write_text("resume")
    (tmp_path / "photo.jpg").write_text("photo")

    organize_files(tmp_path)
    restored_files = undo_last_organization(tmp_path)

    assert len(restored_files) == 2
    assert (tmp_path / "resume.pdf").exists()
    assert (tmp_path / "photo.jpg").exists()
    assert not (tmp_path / ".clario_undo.json").exists()


def test_organize_files_invalid_folder(tmp_path):
    missing_folder = tmp_path / "missing"

    try:
        organize_files(missing_folder)
    except FileNotFoundError:
        assert True
    else:
        assert False, "Expected FileNotFoundError"
