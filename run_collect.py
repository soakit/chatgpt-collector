# -*- coding: utf-8 -*-
"""Load .env BEFORE importing pipeline (pipeline reads GITHUB_TOKEN at import time),
then run repository.py's CLI as __main__."""
import runpy
import sys

import utils

utils.load_dotenv()

sys.argv = [
    "repository.py",
    "-u", "songquanpeng",
    "-r", "one-api",
    "-g", "-i", "-b",
    "-p", "data/storage.json",
    "-m", "gpt-3.5-turbo",
]
runpy.run_path("repository.py", run_name="__main__")
