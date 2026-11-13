"""Select an explicitly named sibling research output; never change geometry."""
import re

def select_review_folder(root, default, name):
    if name is None:
        return default
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError("review folder must be a simple research directory name")
    return root / "hardware/v10/research" / name
