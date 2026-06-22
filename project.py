"""
Clario: A Smart File Organizer

A Python app that brings clarity to messy folders by sorting files into category
folders, previewing changes, preventing filename conflicts, supporting undo, and
providing both a desktop GUI and a command-line fallback.
"""

from pathlib import Path
from datetime import datetime
import json
import shutil


UNDO_FILENAME = ".clario_undo.json"

CATEGORIES = {
    "PDFs": {".pdf"},
    "Documents": {".doc", ".docx", ".txt", ".rtf", ".md"},
    "Spreadsheets": {".csv", ".xls", ".xlsx"},
    "Presentations": {".ppt", ".pptx"},
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".tiff"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".webm"},
    "Audio": {".mp3", ".wav", ".aac", ".flac", ".m4a", ".ogg"},
    "Archives": {".zip", ".rar", ".tar", ".gz", ".7z"},
    "Code": {
        ".py",
        ".js",
        ".html",
        ".css",
        ".java",
        ".cpp",
        ".c",
        ".cs",
        ".json",
        ".xml",
        ".sql",
    },
    "Executables": {".exe", ".msi", ".bat", ".cmd", ".sh"},
}

CATEGORY_FOLDERS = set(CATEGORIES) | {"Others"}


def main():
    """Launch Clario's desktop interface, or use CLI mode if GUI is unavailable."""
    try:
        launch_gui()
    except ImportError:
        print("GUI support is not available. Opening command-line mode instead.\n")
        run_cli()
    except Exception as error:
        if error.__class__.__name__ == "TclError":
            print("A desktop display is not available. Opening command-line mode instead.\n")
            run_cli()
        else:
            raise


def run_cli():
    """Run Clario from the command line."""
    print("Clario: A Smart File Organizer")
    print("Clario brings clarity to cluttered folders.")

    while True:
        print("\nMenu")
        print("1. Preview organization")
        print("2. Organize folder")
        print("3. Undo last organization")
        print("4. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            folder = input("Enter the folder path to preview: ").strip()
            run_preview(folder)
        elif choice == "2":
            folder = input("Enter the folder path you want to organize: ").strip()
            run_organizer(folder)
        elif choice == "3":
            folder = input("Enter the folder path to undo: ").strip()
            run_undo(folder)
        elif choice == "4":
            print("Goodbye from Clario.")
            break
        else:
            print("Please choose 1, 2, 3, or 4.")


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
    for item in sorted(folder.iterdir()):
        if should_skip_item(item):
            continue

        category = get_category(item.name)
        destination = folder / category / item.name
        preview.append(
            {
                "filename": item.name,
                "category": category,
                "source": str(item),
                "destination": str(destination),
            }
        )

    return preview


def organize_files(folder_path):
    """Organize files in a folder and return details about moved files."""
    folder = Path(folder_path)
    validate_folder(folder)

    moved_files = []

    for item in sorted(folder.iterdir()):
        if should_skip_item(item):
            continue

        category = get_category(item.name)
        category_folder = folder / category
        category_folder.mkdir(exist_ok=True)

        destination = get_unique_path(category_folder / item.name)
        original_source = item
        shutil.move(str(original_source), str(destination))

        moved_files.append(
            {
                "filename": original_source.name,
                "category": category,
                "source": str(original_source),
                "destination": str(destination),
            }
        )

    if moved_files:
        save_undo_log(folder, moved_files)

    return moved_files


def generate_summary(moved_files):
    """Create a readable summary of organized files."""
    if not moved_files:
        return "No files were organized."

    counts = count_by_category(moved_files)
    lines = [
        "Clario Summary",
        "--------------",
        "Organization complete!",
        f"Total files organized: {len(moved_files)}",
        "",
        "Files by category:",
    ]

    for category in sorted(counts):
        lines.append(f"- {category}: {counts[category]}")

    return "\n".join(lines)


def format_preview(preview):
    """Create readable preview text from preview data."""
    if not preview:
        return "No files found to organize."

    lines = ["Preview", "-------"]
    for item in preview:
        lines.append(f"{item['filename']}  ->  {item['category']}/")
    return "\n".join(lines)


def count_by_category(moved_files):
    """Return a dictionary that counts moved files by category."""
    counts = {}
    for file_info in moved_files:
        category = file_info["category"]
        counts[category] = counts.get(category, 0) + 1
    return counts


def undo_last_organization(folder_path):
    """Undo the last organization using Clario's undo log."""
    folder = Path(folder_path)
    validate_folder(folder)

    undo_path = folder / UNDO_FILENAME
    if not undo_path.exists():
        return []

    data = json.loads(undo_path.read_text(encoding="utf-8"))
    moves = data.get("moves", [])
    restored_files = []

    for move in reversed(moves):
        destination = Path(move["destination"])
        source = Path(move["source"])

        if not destination.exists():
            continue

        restore_path = get_unique_path(source)
        restore_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(destination), str(restore_path))

        restored_files.append(
            {
                "filename": restore_path.name,
                "source": str(destination),
                "destination": str(restore_path),
            }
        )

    remove_empty_category_folders(folder)
    undo_path.unlink(missing_ok=True)
    return restored_files


def save_undo_log(folder, moved_files):
    """Save an undo log for the most recent organization."""
    undo_path = Path(folder) / UNDO_FILENAME
    undo_data = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "moves": moved_files,
    }
    undo_path.write_text(json.dumps(undo_data, indent=2), encoding="utf-8")


def remove_empty_category_folders(folder):
    """Remove Clario category folders if they are empty."""
    folder = Path(folder)
    for category in CATEGORY_FOLDERS:
        category_folder = folder / category
        if category_folder.exists() and category_folder.is_dir():
            try:
                category_folder.rmdir()
            except OSError:
                pass


def should_skip_item(item):
    """Return True if an item should not be organized."""
    return not item.is_file() or item.name == UNDO_FILENAME


def validate_folder(folder):
    """Raise an error if folder is not a valid directory."""
    if not folder.exists():
        raise FileNotFoundError("Folder does not exist")
    if not folder.is_dir():
        raise NotADirectoryError("Path is not a folder")


def launch_gui():
    """Launch Clario's polished graphical desktop interface."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext, ttk

    root = tk.Tk()
    root.title("Clario - Smart File Organizer")
    root.geometry("980x680")
    root.minsize(880, 600)
    root.configure(bg="#f4f7fb")

    colors = {
        "background": "#f4f7fb",
        "surface": "#ffffff",
        "surface_soft": "#eef4ff",
        "primary": "#315efb",
        "primary_hover": "#2148c8",
        "success": "#0f9f6e",
        "warning": "#f59e0b",
        "danger": "#ef4444",
        "text": "#172033",
        "muted": "#667085",
        "border": "#d7deea",
        "output": "#0f172a",
        "output_text": "#e5edf9",
    }

    folder_var = tk.StringVar()
    status_var = tk.StringVar(value="Ready. Choose a folder to begin.")
    selected_preview = []

    def configure_styles():
        style = ttk.Style(root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        default_font = ("Segoe UI", 10)
        root.option_add("*Font", default_font)

        style.configure("App.TFrame", background=colors["background"])
        style.configure("Card.TFrame", background=colors["surface"], relief="flat")
        style.configure("Soft.TFrame", background=colors["surface_soft"], relief="flat")
        style.configure("Title.TLabel", background=colors["surface"], foreground=colors["text"], font=("Segoe UI", 28, "bold"))
        style.configure("Subtitle.TLabel", background=colors["surface"], foreground=colors["muted"], font=("Segoe UI", 11))
        style.configure("CardTitle.TLabel", background=colors["surface"], foreground=colors["text"], font=("Segoe UI", 13, "bold"))
        style.configure("Muted.TLabel", background=colors["surface"], foreground=colors["muted"], font=("Segoe UI", 10))
        style.configure("SoftTitle.TLabel", background=colors["surface_soft"], foreground=colors["text"], font=("Segoe UI", 11, "bold"))
        style.configure("SoftMuted.TLabel", background=colors["surface_soft"], foreground=colors["muted"], font=("Segoe UI", 9))
        style.configure("Status.TLabel", background=colors["background"], foreground=colors["muted"], font=("Segoe UI", 9))
        style.configure("Path.TEntry", fieldbackground="#ffffff", bordercolor=colors["border"], lightcolor=colors["border"], darkcolor=colors["border"], padding=9)
        style.configure("Primary.TButton", background=colors["primary"], foreground="#ffffff", borderwidth=0, focusthickness=0, padding=(18, 11), font=("Segoe UI", 10, "bold"))
        style.map("Primary.TButton", background=[("active", colors["primary_hover"]), ("pressed", colors["primary_hover"])] , foreground=[("disabled", "#dbe4ff")])
        style.configure("Secondary.TButton", background="#ffffff", foreground=colors["text"], borderwidth=1, bordercolor=colors["border"], focusthickness=0, padding=(16, 10), font=("Segoe UI", 10, "bold"))
        style.map("Secondary.TButton", background=[("active", "#edf2ff"), ("pressed", "#e5edff")])
        style.configure("Danger.TButton", background="#fff1f2", foreground=colors["danger"], borderwidth=1, bordercolor="#fecdd3", focusthickness=0, padding=(16, 10), font=("Segoe UI", 10, "bold"))
        style.map("Danger.TButton", background=[("active", "#ffe4e6"), ("pressed", "#ffe4e6")])

    configure_styles()

    def clear_frame(frame):
        for widget in frame.winfo_children():
            widget.destroy()

    def set_status(message):
        status_var.set(message)

    def show_message(message, status=None):
        output_box.config(state="normal")
        output_box.delete("1.0", tk.END)
        output_box.insert(tk.END, message)
        output_box.config(state="disabled")
        if status:
            set_status(status)

    def show_preview_cards(preview):
        clear_frame(preview_list)
        if not preview:
            empty = ttk.Frame(preview_list, style="Soft.TFrame", padding=18)
            empty.pack(fill="x", pady=(0, 10))
            ttk.Label(empty, text="No files found", style="SoftTitle.TLabel").pack(anchor="w")
            ttk.Label(empty, text="This folder has no loose files for Clario to organize.", style="SoftMuted.TLabel").pack(anchor="w", pady=(4, 0))
            return

        for item in preview[:12]:
            row = ttk.Frame(preview_list, style="Soft.TFrame", padding=12)
            row.pack(fill="x", pady=(0, 8))
            ttk.Label(row, text=item["filename"], style="SoftTitle.TLabel").pack(side="left", fill="x", expand=True, anchor="w")
            ttk.Label(row, text=f"to {item['category']}/", style="SoftMuted.TLabel").pack(side="right", anchor="e")

        if len(preview) > 12:
            more = ttk.Label(
                preview_list,
                text=f"+ {len(preview) - 12} more file(s) shown in the details panel",
                style="Muted.TLabel",
            )
            more.pack(anchor="w", pady=(0, 8))

    def update_stats(preview):
        total_value.config(text=str(len(preview)))
        categories = count_by_category(preview) if preview else {}
        category_value.config(text=str(len(categories)))
        top_category = "-"
        if categories:
            top_category = max(categories, key=categories.get)
        top_value.config(text=top_category)

    def get_selected_folder():
        folder = folder_var.get().strip()
        if not folder:
            messagebox.showwarning("Choose a folder", "Please choose a folder first using Browse.")
            return None
        return folder

    def handle_error(error):
        if isinstance(error, FileNotFoundError):
            messagebox.showerror("Folder not found", "That folder does not exist.")
            set_status("Folder not found. Please choose a valid folder.")
        elif isinstance(error, NotADirectoryError):
            messagebox.showerror("Invalid path", "That path is not a folder.")
            set_status("Invalid path. Please choose a folder.")
        else:
            messagebox.showerror("Clario error", str(error))
            set_status("Something went wrong.")

    def browse_folder():
        selected_folder = filedialog.askdirectory(title="Choose a folder to organize")
        if selected_folder:
            folder_var.set(selected_folder)
            set_status("Folder selected. Click Preview to inspect files.")
            show_message(
                "Folder selected\n\n"
                f"{selected_folder}\n\n"
                "Next step: click Preview to see how Clario will organize this folder.",
            )

    def preview_action():
        nonlocal selected_preview
        folder = get_selected_folder()
        if not folder:
            return
        try:
            selected_preview = preview_organization(folder)
        except (FileNotFoundError, NotADirectoryError) as error:
            handle_error(error)
            return

        update_stats(selected_preview)
        show_preview_cards(selected_preview)
        show_message(format_preview(selected_preview), f"Preview ready: {len(selected_preview)} file(s) found.")

    def organize_action():
        nonlocal selected_preview
        folder = get_selected_folder()
        if not folder:
            return
        try:
            selected_preview = preview_organization(folder)
        except (FileNotFoundError, NotADirectoryError) as error:
            handle_error(error)
            return

        update_stats(selected_preview)
        show_preview_cards(selected_preview)

        if not selected_preview:
            show_message("No files found to organize.", "Nothing to organize.")
            return

        confirmed = messagebox.askyesno(
            "Organize files?",
            f"Clario will organize {len(selected_preview)} file(s) into category folders.\n\nContinue?",
        )
        if not confirmed:
            set_status("Organization cancelled.")
            return

        moved_files = organize_files(folder)
        update_stats([])
        show_preview_cards([])
        show_message(generate_summary(moved_files) + "\n\nUndo is available with the Undo Last button.", "Organization complete.")

    def undo_action():
        folder = get_selected_folder()
        if not folder:
            return

        confirmed = messagebox.askyesno(
            "Undo last organization?",
            "Clario will move files from category folders back to their previous locations.\n\nContinue?",
        )
        if not confirmed:
            set_status("Undo cancelled.")
            return

        try:
            restored_files = undo_last_organization(folder)
        except (FileNotFoundError, NotADirectoryError) as error:
            handle_error(error)
            return

        if not restored_files:
            show_message("No undo history found, or no files could be restored.", "No undo history found.")
        else:
            update_stats([])
            show_preview_cards([])
            show_message(
                "Undo complete!\n\n"
                f"Total files restored: {len(restored_files)}\n\n"
                "Your folder has been returned to its previous state as much as possible.",
                "Undo complete.",
            )

    outer = ttk.Frame(root, style="App.TFrame", padding=22)
    outer.pack(fill="both", expand=True)

    shell = ttk.Frame(outer, style="Card.TFrame", padding=0)
    shell.pack(fill="both", expand=True)

    header = ttk.Frame(shell, style="Card.TFrame", padding=(26, 22, 26, 16))
    header.pack(fill="x")

    title_area = ttk.Frame(header, style="Card.TFrame")
    title_area.pack(side="left", fill="x", expand=True)
    ttk.Label(title_area, text="Clario", style="Title.TLabel").pack(anchor="w")
    ttk.Label(title_area, text="A clean, safe, and stylish file organizer.", style="Subtitle.TLabel").pack(anchor="w", pady=(2, 0))

    ttk.Button(header, text="Exit", style="Secondary.TButton", command=root.destroy).pack(side="right", padx=(12, 0))

    path_card = ttk.Frame(shell, style="Card.TFrame", padding=(26, 0, 26, 18))
    path_card.pack(fill="x")

    ttk.Label(path_card, text="Folder", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))
    path_row = ttk.Frame(path_card, style="Card.TFrame")
    path_row.pack(fill="x")

    folder_entry = ttk.Entry(path_row, textvariable=folder_var, style="Path.TEntry")
    folder_entry.pack(side="left", fill="x", expand=True)
    ttk.Button(path_row, text="Browse", style="Primary.TButton", command=browse_folder).pack(side="left", padx=(10, 0))

    body = ttk.Frame(shell, style="Card.TFrame", padding=(26, 4, 26, 18))
    body.pack(fill="both", expand=True)

    left_panel = ttk.Frame(body, style="Card.TFrame")
    left_panel.pack(side="left", fill="both", expand=True)

    right_panel = ttk.Frame(body, style="Card.TFrame", width=280)
    right_panel.pack(side="right", fill="y", padx=(18, 0))
    right_panel.pack_propagate(False)

    action_bar = ttk.Frame(left_panel, style="Card.TFrame")
    action_bar.pack(fill="x", pady=(0, 14))
    ttk.Button(action_bar, text="Preview", style="Secondary.TButton", command=preview_action).pack(side="left")
    ttk.Button(action_bar, text="Organize", style="Primary.TButton", command=organize_action).pack(side="left", padx=(10, 0))
    ttk.Button(action_bar, text="Undo Last", style="Danger.TButton", command=undo_action).pack(side="left", padx=(10, 0))

    ttk.Label(left_panel, text="Details", style="CardTitle.TLabel").pack(anchor="w")
    ttk.Label(left_panel, text="Preview and results appear here before anything is moved.", style="Muted.TLabel").pack(anchor="w", pady=(2, 8))

    output_box = scrolledtext.ScrolledText(
        left_panel,
        wrap="word",
        height=16,
        bg=colors["output"],
        fg=colors["output_text"],
        insertbackground=colors["output_text"],
        relief="flat",
        borderwidth=0,
        padx=16,
        pady=14,
        font=("Consolas", 10),
    )
    output_box.pack(fill="both", expand=True)

    stats_card = ttk.Frame(right_panel, style="Soft.TFrame", padding=16)
    stats_card.pack(fill="x", pady=(0, 14))
    ttk.Label(stats_card, text="Quick Summary", style="SoftTitle.TLabel").pack(anchor="w")

    stats_grid = ttk.Frame(stats_card, style="Soft.TFrame")
    stats_grid.pack(fill="x", pady=(12, 0))

    def add_stat(row, title):
        ttk.Label(stats_grid, text=title, style="SoftMuted.TLabel").grid(row=row, column=0, sticky="w", pady=4)
        label = ttk.Label(stats_grid, text="0", style="SoftTitle.TLabel")
        label.grid(row=row, column=1, sticky="e", pady=4)
        stats_grid.columnconfigure(0, weight=1)
        return label

    total_value = add_stat(0, "Files found")
    category_value = add_stat(1, "Categories")
    top_value = add_stat(2, "Top category")
    top_value.config(text="-")

    ttk.Label(right_panel, text="Preview List", style="CardTitle.TLabel").pack(anchor="w")
    ttk.Label(right_panel, text="A quick glance at the first files Clario will move.", style="Muted.TLabel").pack(anchor="w", pady=(2, 10))

    preview_list = ttk.Frame(right_panel, style="Card.TFrame")
    preview_list.pack(fill="both", expand=True)

    status = ttk.Label(outer, textvariable=status_var, style="Status.TLabel")
    status.pack(anchor="w", pady=(10, 0))

    show_preview_cards([])
    show_message(
        "Welcome to Clario\n\n"
        "1. Click Browse to choose a folder.\n"
        "2. Click Preview to inspect files safely.\n"
        "3. Click Organize to move files into clean category folders.\n"
        "4. Use Undo Last to reverse the most recent organization.\n\n"
        "Tip: Clario ignores folders and protects duplicate file names automatically.",
    )

    root.mainloop()

def run_preview(folder_path):
    """Print a preview for the user."""
    try:
        preview = preview_organization(folder_path)
    except FileNotFoundError:
        print("Error: That folder does not exist.")
        return
    except NotADirectoryError:
        print("Error: That path is not a folder.")
        return

    print("\n" + format_preview(preview))


def run_organizer(folder_path):
    """Preview and organize files after user confirmation."""
    try:
        preview = preview_organization(folder_path)
    except FileNotFoundError:
        print("Error: That folder does not exist.")
        return
    except NotADirectoryError:
        print("Error: That path is not a folder.")
        return

    if not preview:
        print("No files found to organize.")
        return

    print("\n" + format_preview(preview))

    choice = input("\nOrganize these files? (y/n): ").strip().lower()
    if choice != "y":
        print("Organization cancelled.")
        return

    moved_files = organize_files(folder_path)
    print("\n" + generate_summary(moved_files))
    print("\nUndo is available from the main menu.")


def run_undo(folder_path):
    """Undo the last organization and print the result."""
    try:
        restored_files = undo_last_organization(folder_path)
    except FileNotFoundError:
        print("Error: That folder does not exist.")
        return
    except NotADirectoryError:
        print("Error: That path is not a folder.")
        return

    if not restored_files:
        print("No undo history found, or no files could be restored.")
        return

    print("\nUndo complete!")
    print(f"Total files restored: {len(restored_files)}")


if __name__ == "__main__":
    main()
