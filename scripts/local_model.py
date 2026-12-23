"""Install verified Windows CPU archives and run the loopback model service."""

import hashlib
import subprocess
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

folder = Path(__file__).resolve().parents[1] / ".local"
folder.mkdir(exist_ok=True)
model = "qwen2.5-1.5b-instruct-q4_k_m"
files = [
    (
        "server.zip",
        "https://github.com/ggml-org/llama.cpp/releases/download/b13665/llama-b13665-bin-win-cpu-x64.zip",
        27763191,
        "9a0ff002897762f7b34addbd3db21062c21d794197024d5fc8156325374348be",
    ),
    (
        model + ".gguf",
        "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/"
        + model
        + ".gguf?download=true",
        1117320736,
        "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
    ),
]


def check(path, sha):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == sha


def install(name, url, size, sha):
    path = folder / name
    if path.exists() and check(path, sha):
        return path
    chunk = 8 * 1024**2

    def part(start):
        end = min(start + chunk, size) - 1
        piece = folder / (name + "." + str(start))
        if piece.exists() and piece.stat().st_size == end - start + 1:
            return piece
        for attempt in range(5):
            try:
                req = urllib.request.Request(
                    url, headers={"Range": f"bytes={start}-{end}"}
                )
                with urllib.request.urlopen(req, timeout=60) as r:
                    if r.status == 200 and start == 0:
                        with path.open("wb") as out:
                            while data := r.read(1024**2):
                                out.write(data)
                        return path
                    if (
                        r.status != 206
                        or r.headers["Content-Range"] != f"bytes {start}-{end}/{size}"
                    ):
                        raise ValueError("Invalid content range")
                    data = r.read()
                    if len(data) != end - start + 1:
                        raise ValueError("Incomplete download")
                piece.write_bytes(data)
                print(name, end + 1, flush=True)
                return piece
            except Exception as error:
                print(name, start, type(error).__name__, flush=True)
                if attempt == 4:
                    raise
                time.sleep(2**attempt)

    first = part(0)
    if first != path:
        with ThreadPoolExecutor(6) as pool:
            pieces = [first, *pool.map(part, range(chunk, size, chunk))]
        with path.open("wb") as out:
            for piece in pieces:
                out.write(piece.read_bytes())
        for piece in pieces:
            piece.unlink()
    if not check(path, sha):
        raise ValueError("SHA-256 mismatch: " + name)
    return path


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        archive, weights = pool.map(lambda args: install(*args), files)
    binary = folder / "llama"
    with zipfile.ZipFile(archive) as z:
        z.extractall(binary)
    subprocess.run(
        [
            str(next(binary.rglob("llama-server.exe"))),
            "-m",
            str(weights),
            "--alias",
            model,
            "--host",
            "127.0.0.1",
            "--port",
            "8091",
            "-c",
            "4096",
            "-t",
            "6",
            "-np",
            "1",
            "--no-webui",
        ],
        check=True,
    )
