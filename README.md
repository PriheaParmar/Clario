# Clario: A Smart File Organizer

Clario is a Python command-line app that organizes messy folders by sorting files into category folders such as Documents, Images, Videos, Audio, Archives, Code, and Others.

## Features

- Scans a folder chosen by the user
- Categorizes files by extension
- Moves files into organized category folders
- Prevents overwriting duplicate filenames
- Shows a preview before moving files
- Displays a clear summary after organizing

## Project Structure

```text
clario/
├── project.py
├── test_project.py
├── requirements.txt
└── README.md
```

## How to Run

```bash
python project.py
```

## How to Test

```bash
pytest test_project.py
```

## Requirements

Clario uses only Python built-in libraries, so `requirements.txt` is empty.
