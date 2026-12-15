"""Where the project keeps its files. data/ holds the downloaded corpus (gitignored, re-downloadable);
results worth keeping (eval runs) go under results/ and are committed."""

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"
