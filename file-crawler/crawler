#!/usr/bin/env python3

import argparse
import os
import re
import sys
import subprocess
from pathlib import Path
from collections import Counter, defaultdict

# --- Configuration ---
# If a folder has more than this many subfolders, we attempt to cluster/collapse them.
COLLAPSE_THRESHOLD = 3 

# Global buffer to store the output lines for the clipboard
output_buffer = []

def safe_print(text):
    """Prints to console and appends to the global buffer."""
    print(text)
    output_buffer.append(text)

def copy_to_clipboard(text):
    """Pipes text to the macOS pbcopy command."""
    try:
        # 'pbcopy' is the standard macOS command for the clipboard
        subprocess.run("pbcopy", input=text, text=True, check=True)
        print("\n(Structure copied to clipboard!)")
    except FileNotFoundError:
        print("\n(Error: 'pbcopy' not found. Are you on macOS?)")
    except Exception as e:
        print(f"\n(Error copying to clipboard: {e})")

class SchemaNode:
    def __init__(self, name):
        self.name = name
        self.files = Counter()  # Stores extension -> count
        self.subdirs = {}       # Stores name -> SchemaNode
        self.count = 1          # How many real folders does this node represent?

    def add_file(self, filename):
        """Records a file occurrence by extension."""
        ext = Path(filename).suffix
        if not ext:
            ext = "no-extension"
        self.files[ext] += 1

    def merge(self, other_node):
        """Merges another SchemaNode into this one (aggregating counts)."""
        self.count += other_node.count
        self.files += other_node.files
        
        for name, other_child in other_node.subdirs.items():
            if name in self.subdirs:
                self.subdirs[name].merge(other_child)
            else:
                self.subdirs[name] = other_child

def analyze_directory(path):
    """Recursively builds a SchemaNode from a real directory."""
    node = SchemaNode(path.name)
    
    try:
        with os.scandir(path) as it:
            entries = list(it)
    except PermissionError:
        return node

    fs = []
    ds = []
    for entry in entries:
        if entry.is_file(follow_symlinks=False):
            fs.append(entry.name)
        elif entry.is_dir(follow_symlinks=False):
            ds.append(entry)

    # 1. Process Files
    for f in fs:
        node.add_file(f)

    # 2. Process Directories
    if len(ds) <= COLLAPSE_THRESHOLD:
        for d in ds:
            child_node = analyze_directory(Path(d.path))
            node.subdirs[d.name] = child_node
    else:
        # CLUSTERING LOGIC
        clusters = defaultdict(list)
        
        for d in ds:
            name = d.name
            if re.match(r'^\d+$', name):
                clusters['<numeric_id>'].append(d)
            elif re.match(r'^[a-f0-9\-]{30,}$', name, re.IGNORECASE):
                clusters['<uuid>'].append(d)
            elif '_' in name:
                prefix = name.split('_')[0] + "_*"
                clusters[prefix].append(d)
            else:
                clusters['<id_string>'].append(d)

        for pattern, dir_list in clusters.items():
            if len(dir_list) == 1:
                real_d = dir_list[0]
                child_node = analyze_directory(Path(real_d.path))
                node.subdirs[real_d.name] = child_node
            else:
                merged_node = SchemaNode(f"{pattern}")
                merged_node.count = 0
                for real_d in dir_list:
                    child_tree = analyze_directory(Path(real_d.path))
                    merged_node.merge(child_tree)
                node.subdirs[pattern] = merged_node

    return node

def print_tree(schema_node, prefix=""):
    # Format: name (count if > 1)
    count_label = f" ({schema_node.count} folders)" if schema_node.count > 1 else ""
    safe_print(f"{prefix}├── {schema_node.name}/{count_label}")

    # Files Summary
    if schema_node.files:
        file_desc = []
        for ext, count in schema_node.files.items():
            file_desc.append(f"*{ext} x{count}")
        safe_print(f"{prefix}│   └── [Files: {', '.join(sorted(file_desc))}]")

    # Subdirectories
    sorted_subdirs = sorted(schema_node.subdirs.items())
    for i, (name, child) in enumerate(sorted_subdirs):
        # We don't check for is_last here strictly for visual simplicity in the recursion 
        # (keeping lines connected often looks better for deep schemas)
        extension = "│   " 
        print_tree(child, prefix + extension)

def main():
    parser = argparse.ArgumentParser(description="Crawls a large dataset folder to extract structure schema.")
    parser.add_argument("path", nargs="?", default=".", help="Path to the dataset root.")
    parser.add_argument("--c", action="store_true", help="Copy output to clipboard.")
    
    args = parser.parse_args()
    
    root_path = Path(args.path)
    if not root_path.exists():
        print("Path does not exist.")
        return

    print(f"Scanning and abstracting structure for: {root_path.resolve()}...\n")
    
    # Build schema
    root_schema = analyze_directory(root_path)
    root_schema.name = root_path.name
    
    # Print Root
    safe_print(f"{root_path.name}/")
    
    if root_schema.files:
        file_desc = []
        for ext, count in root_schema.files.items():
            file_desc.append(f"*{ext} x{count}")
        safe_print(f"└── [Files: {', '.join(sorted(file_desc))}]")

    for name, child in sorted(root_schema.subdirs.items()):
        print_tree(child, "")

    # Handle Clipboard
    if args.c:
        full_text = "\n".join(output_buffer)
        copy_to_clipboard(full_text)

if __name__ == "__main__":
    main()