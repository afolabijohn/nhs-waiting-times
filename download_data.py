"""Download the three NHS England files and save the tables this project uses to data/.

    python download_data.py            # fetch the files
    python download_data.py FOLDER     # use copies already in FOLDER
"""
import hashlib
import sys
import tempfile
import urllib.request
from pathlib import Path

from waits.data import DATA, FILES, read_history, read_month


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tmp)
        for name, url in FILES.items():
            path = folder / (name + Path(url).suffix)
            if len(sys.argv) < 2:
                request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research script)"})
                with urllib.request.urlopen(request, timeout=120) as reply:
                    path.write_bytes(reply.read())
            if name == "history":
                read_history(path).to_csv(DATA / "history.csv", index=False)
            else:  # mtime=0 so the same data always gives the same file
                read_month(path).to_csv(DATA / f"{name}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
            print(name, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
