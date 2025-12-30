#!/usr/bin/env python3

import argparse
import os
from pathlib import Path
import sys

def format_size(size):
    """Converts bytes to a human-readable string (e.g., 1.2 MB)."""
    power = 2**10
    n = 0
    power_labels = {0 : '', 1: 'KB', 2: 'MB', 3: 'GB', 4: 'TB'}
    while size > power:
        size /= power
        n += 1
    return f"{size:.2f} {power_labels.get(n, 'PB')}"

def get_directory_size(path):
    """Recursively calculates the size of a directory."""
    total = 0
    try:
        for entry in os.scandir(path):
            if entry.is_file(follow_symlinks=False):
                total += entry.stat().st_size
            elif entry.is_dir(follow_symlinks=False):
                total += get_directory_size(entry.path)
    except (PermissionError, OSError):
        # Skip folders we don't have permission to access
        pass
    return total

def generate_tree(dir_path, show_size=False, prefix=""):
    """
    Recursively prints the tree structure.
    
    Args:
        dir_path (Path): The directory to iterate.
        show_size (bool): Whether to calculate and show sizes.
        prefix (str): The visual prefix string for the current level.
    """
    try:
        # Get all entries in the directory and sort them alphabetically
        # We filter out hidden files (starting with .) to keep it clean, 
        # remove the list comprehension condition if you want to see hidden files.
        entries = sorted([x for x in dir_path.iterdir() if not x.name.startswith('.')])
    except (PermissionError, OSError) as e:
        print(f"{prefix}└── [Access Denied]")
        return

    total_entries = len(entries)
    
    for index, entry in enumerate(entries):
        is_last = (index == total_entries - 1)
        
        # specific visual connectors
        connector = "└── " if is_last else "├── "
        
        # Prepare the size string if requested
        size_str = ""
        if show_size:
            if entry.is_dir():
                s = get_directory_size(entry)
            else:
                s = entry.stat().st_size
            size_str = f" [{format_size(s)}]"

        # Print the current item
        print(f"{prefix}{connector}{entry.name}{size_str}")

        # If it's a directory, recurse into it
        if entry.is_dir():
            # Adjust the prefix for the children
            extension = "    " if is_last else "│   "
            generate_tree(entry, show_size, prefix + extension)

def main():
    parser = argparse.ArgumentParser(description="Display directory tree with optional size usage.")
    parser.add_argument("path", nargs="?", default=".", help="The path to the directory (default: current directory).")
    parser.add_argument("--s", action="store_true", help="Display size of files and folders.")
    
    args = parser.parse_args()
    
    root_path = Path(args.path)
    
    if not root_path.exists():
        print(f"Error: The path '{root_path}' does not exist.")
        sys.exit(1)

    if not root_path.is_dir():
        # If the user points to a file, just list the file
        sz = ""
        if args.s:
            sz = f" [{format_size(root_path.stat().st_size)}]"
        print(f"{root_path.name}{sz}")
        return

    # Print the root directory name
    root_size = ""
    if args.s:
        root_size = f" [{format_size(get_directory_size(root_path))}]"
    
    # Use absolute path for clarity in the header, or just .name
    print(f"{root_path.resolve()}{root_size}")
    
    # Start the recursion
    generate_tree(root_path, args.s)

if __name__ == "__main__":
    main()