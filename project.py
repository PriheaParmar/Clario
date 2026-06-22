"""
Clario: A Smart File Organizer

A command-line Python app that organizes files in a folder into category
folders such as Documents, Images, Videos, Audio, Archives, Code, and Others.
"""

from pathlib import Path
import shutil


CATEGORIES = {
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".csv", ".xlsx", ".ppt", ".pptx"},
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv"},
    "Audio": {".mp3", ".wav", ".aac", ".flac", ".m4a", ".ogg"},
    "Archives": {".zip", ".rar", ".tar", ".gz", ".7z"},
    "Code": {".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".cs", ".json", ".xml"},
}

CATEGORY_FOLDERS = set(CATEGORIES) | {"Others"}


def main():
    """Run Clario from the command line."""
    print("Clario: A Smart File Organizer")
    folder = input("Enter the folder path you want to organize: ").strip()

    try:
        preview = preview_organization(folder)
    except FileNotFoundError:
        print("Error: That folder does not exist.")
        return
    except NotADirectoryError:
        print("Error: That path is not a folder.")
        return

    if not preview:
        print("No files found to organize.")
        return

    print("\nPreview:")
    for item in preview:
        print(f"- {item['filename']} -> {item['category']}/")

    choice = input("\nOrganize these files? (y/n): ").strip().lower()
    if choice != "y":
        print("Organization cancelled.")
        return

    moved_files = organize_files(folder)
    print("\n" + generate_summary(moved_files))


def get_category(filename):
    """Return a category name based on a file's extension."""
    extension = Path(filename).suffix.lower()

    for category, extensions in CATEGORIES.items():
        if extension in extensions:
            return category

    return "Others"


def get_unique_path(destination):
    """Return a path that does not already exist by adding a number if needed."""
    destination = Path(destination)

    if not destination.exists():
        return destination

    parent = destination.parent
    stem = destination.stem
    suffix = destination.suffix
    counter = 1

    while True:
        new_destination = parent / f"{stem}_{counter}{suffix}"
        if not new_destination.exists():
            return new_destination
        counter += 1


def preview_organization(folder_path):
    """Return a preview of files and their future categories without moving them."""
    folder = Path(folder_path)
    validate_folder(folder)

    preview = []
    for item in folder.iterdir():
        if item.is_file():
            category = get_category(item.name)
            preview.append({"filename": item.name, "category": category})

    return preview


def organize_files(folder_path):
    """Organize files in a folder and return details about moved files."""
    folder = Path(folder_path)
    validate_folder(folder)

    moved_files = []

    for item in folder.iterdir():
        if not item.is_file():
            continue

        category = get_category(item.name)
        category_folder = folder / category
        category_folder.mkdir(exist_ok=True)

        destination = get_unique_path(category_folder / item.name)
        shutil.move(str(item), str(destination))

        moved_files.append(
            {
                "filename": item.name,
                "category": category,
                "destination": str(destination),
            }
        )

    return moved_files


def generate_summary(moved_files):
    """Create a readable summary of organized files."""
    if not moved_files:
        return "No files were organized."

    counts = {}
    for file_info in moved_files:
        category = file_info["category"]
        counts[category] = counts.get(category, 0) + 1

    lines = ["Organization complete!", f"Total files organized: {len(moved_files)}"]

    for category in sorted(counts):
        lines.append(f"{category}: {counts[category]}")

    return "\n".join(lines)


def validate_folder(folder):
    """Raise an error if folder is not a valid directory."""
    if not folder.exists():
        raise FileNotFoundError("Folder does not exist")
    if not folder.is_dir():
        raise NotADirectoryError("Path is not a folder")


if __name__ == "__main__":
    main()
