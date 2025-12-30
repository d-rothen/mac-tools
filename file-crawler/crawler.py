#!/usr/bin/env python3

import argparse
import os
import re
from pathlib import Path
from collections import Counter, defaultdict

# --- Configuration ---
# If a folder has more than this many subfolders, we attempt to cluster/collapse them.
COLLAPSE_THRESHOLD = 3 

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

    def get_or_create_subdir(self, name):
        if name not in self.subdirs:
            self.subdirs[name] = SchemaNode(name)
        return self.subdirs[name]

    def merge(self, other_node):
        """Merges another SchemaNode into this one (aggregating counts)."""
        self.count += other_node.count
        
        # Merge file counts
        self.files += other_node.files
        
        # Merge subdirectories recursively
        # We need to be careful: we merge 'fixed' names with 'fixed' names
        # But if we are merging two generic ID folders, their children likely match structure
        for name, other_child in other_node.subdirs.items():
            if name in self.subdirs:
                self.subdirs[name].merge(other_child)
            else:
                self.subdirs[name] = other_child

def analyze_directory(path):
    """Recursively builds a SchemaNode from a real directory."""
    node = SchemaNode(path.name)
    
    try:
        # We read all entries first to decide on clustering
        with os.scandir(path) as it:
            entries = list(it)
    except PermissionError:
        return node

    # Separate files and dirs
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

    # 2. Process Directories (The Intelligent Part)
    # If we have few folders, treat them as explicit distinct folders.
    # If we have many, we try to cluster them.
    
    if len(ds) <= COLLAPSE_THRESHOLD:
        # Just recurse normally
        for d in ds:
            child_node = analyze_directory(Path(d.path))
            node.subdirs[d.name] = child_node
    else:
        # CLUSTERING LOGIC
        # We group folders by common patterns to merge them.
        clusters = defaultdict(list)
        
        for d in ds:
            name = d.name
            # Heuristic 1: Numeric (001, 2023, etc)
            if re.match(r'^\d+$', name):
                clusters['<numeric_id>'].append(d)
            # Heuristic 2: UUID-ish
            elif re.match(r'^[a-f0-9\-]{30,}$', name, re.IGNORECASE):
                clusters['<uuid>'].append(d)
            # Heuristic 3: Common Prefix (e.g. sample_A, sample_B)
            elif '_' in name:
                prefix = name.split('_')[0] + "_*"
                clusters[prefix].append(d)
            # Fallback: Just group them as generic names
            else:
                clusters['<id_string>'].append(d)

        # Now process clusters
        for pattern, dir_list in clusters.items():
            # If a cluster has only 1 item, maybe we shouldn't collapse it? 
            # (Unless we are very deep? Let's keep it simple: if it was grouped, it gets collapsed)
            
            # Create a representative node for this cluster
            # We name it with the pattern (e.g. "sample_*")
            if len(dir_list) == 1:
                # If only one, keep original name
                real_d = dir_list[0]
                child_node = analyze_directory(Path(real_d.path))
                node.subdirs[real_d.name] = child_node
            else:
                # Multiple items: Merge them!
                merged_node = SchemaNode(f"{pattern}")
                merged_node.count = 0 # Will be incremented in merge
                
                # We iterate all dirs in this cluster, analyze them, and merge them into merged_node
                for real_d in dir_list:
                    child_tree = analyze_directory(Path(real_d.path))
                    # We override the name of the child_tree to match the cluster for clean merging
                    # actually, we just merge content
                    merged_node.merge(child_tree)
                
                # Finally add this merged node to our current node
                node.subdirs[pattern] = merged_node

    return node

def print_tree(schema_node, prefix=""):
    # Print Current Node
    # Format: name [count if > 1]
    
    count_label = f" ({schema_node.count} folders)" if schema_node.count > 1 else ""
    print(f"{prefix}├── {schema_node.name}/{count_label}")

    # Print Files Summary
    # We aggregate small file counts
    if schema_node.files:
        file_desc = []
        for ext, count in schema_node.files.items():
            file_desc.append(f"*{ext} x{count}")
        
        # Formatting the file list neatly
        file_str = ", ".join(sorted(file_desc))
        print(f"{prefix}│   └── [Files: {file_str}]")

    # Print Subdirectories
    # Sort by name for consistency
    sorted_subdirs = sorted(schema_node.subdirs.items())
    
    for i, (name, child) in enumerate(sorted_subdirs):
        is_last = (i == len(sorted_subdirs) - 1)
        # Recurse
        # We need to handle the prefix carefully so the lines connect
        extension = "│   " # standard extension
        print_tree(child, prefix + extension)

def main():
    parser = argparse.ArgumentParser(description="Crawls a large dataset folder to extract structure schema.")
    parser.add_argument("path", nargs="?", default=".", help="Path to the dataset root.")
    args = parser.parse_args()
    
    root_path = Path(args.path)
    if not root_path.exists():
        print("Path does not exist.")
        return

    print(f"Scanning and abstracting structure for: {root_path.resolve()}...\n")
    
    # Build the schema
    root_schema = analyze_directory(root_path)
    
    # Root name is usually full path, let's simplify for the tree view
    root_schema.name = root_path.name
    
    # Visualize
    # We skip printing the root connector slightly differently or just call the helper
    # We strip the first level of indentation for the root to look nice
    print(f"{root_path.name}/")
    
    # Manually printing children of root to avoid double printing root
    if root_schema.files:
        file_desc = []
        for ext, count in root_schema.files.items():
            file_desc.append(f"*{ext} x{count}")
        print(f"└── [Files: {', '.join(sorted(file_desc))}]")

    for name, child in sorted(root_schema.subdirs.items()):
        print_tree(child, "")
        

if __name__ == "__main__":
    main()