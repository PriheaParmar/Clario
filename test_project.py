from pathlib import Path

import pytest

from project import (
    generate_summary,
    get_category,
    get_unique_path,
    organize_files,
    preview_organization,
)


def test_get_category():
    assert get_category("resume.pdf") == "Documents"
    assert get_category("photo.JPG") == "Images"
    assert get_category("song.mp3") == "Audio"
    assert get_category("script.py") == "Code"
    assert get_category("unknown.xyz") == "Others"


def test_get_unique_path(tmp_path):
    original = tmp_path / "notes.txt"
    original.write_text("first file")

    unique = get_unique_path(original)

    assert unique == tmp_path / "notes_1.txt"
    assert not unique.exists()


def test_generate_summary():
    moved_files = [
        {"filename": "resume.pdf", "category": "Documents", "destination": "Documents/resume.pdf"},
        {"filename": "notes.txt", "category": "Documents", "destination": "Documents/notes.txt"},
        {"filename": "photo.png", "category": "Images", "destination": "Images/photo.png"},
    ]

    summary = generate_summary(moved_files)

    assert "Organization complete!" in summary
    assert "Total files organized: 3" in summary
    assert "Documents: 2" in summary
    assert "Images: 1" in summary


def test_generate_summary_empty():
    assert generate_summary([]) == "No files were organized."


def test_preview_organization(tmp_path):
    (tmp_path / "resume.pdf").write_text("resume")
    (tmp_path / "image.png").write_text("image")

    preview = preview_organization(tmp_path)

    assert {item["filename"] for item in preview} == {"resume.pdf", "image.png"}
    assert {item["category"] for item in preview} == {"Documents", "Images"}


def test_organize_files(tmp_path):
    (tmp_path / "resume.pdf").write_text("resume")
    (tmp_path / "photo.jpg").write_text("photo")
    (tmp_path / "script.py").write_text("print('hello')")

    moved_files = organize_files(tmp_path)

    assert len(moved_files) == 3
    assert (tmp_path / "Documents" / "resume.pdf").exists()
    assert (tmp_path / "Images" / "photo.jpg").exists()
    assert (tmp_path / "Code" / "script.py").exists()


def test_organize_files_invalid_folder(tmp_path):
    missing_folder = tmp_path / "missing"

    with pytest.raises(FileNotFoundError):
        organize_files(missing_folder)
