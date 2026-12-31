"""Open the visual PDF splitter through the shared desktop launcher."""

import multiprocessing
import sys

from launch import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.argv.insert(1, "split")
    raise SystemExit(main())
