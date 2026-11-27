"""Execute the notebook code cells in order as a local reproducibility check."""
import json
from pathlib import Path
import sys

path = Path(sys.argv[1] if len(sys.argv) > 1 else "kaggle/BoroughSignal-Kaggle.ipynb")
notebook = json.loads(path.read_text())
assert notebook["nbformat"] == 4
scope = {"__name__": "__main__"}
for index, cell in enumerate(notebook["cells"]):
    if cell["cell_type"] == "code":
        print(f"Notebook cell {index}: {cell['id']}", flush=True)
        exec(compile("".join(cell["source"]), f"{path}#{cell['id']}", "exec"), scope)
