"""Drain the transactional clinical queue. Invoke with --once for a single job."""

import argparse
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from core.databases.engine import SessionLocal
from core.services.clinical import process_next


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    while True:
        try:
            with SessionLocal.begin() as db:
                processed = process_next(db)
        except Exception as exc:
            if args.once:
                raise
            logging.getLogger(__name__).error("Clinical queue unavailable (%s)", type(exc).__name__)
            processed = False
        if args.once:
            return
        if not processed:
            time.sleep(5)


if __name__ == "__main__":
    main()
