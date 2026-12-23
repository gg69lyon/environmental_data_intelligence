from pathlib import Path
import hashlib

DATA_DIR = Path("data/raw")

def calculate_sha256(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024),b""):
            sha256.update(chunk)
    return sha256.hexdigest()

def main():
    csv_files = list(DATA_DIR.glob("*.csv"))

    if not csv_files:
        raise FileNotFoundError("Aucun fichier CSV est trouvé dans le répertoire data/raw/")
    
    for file_path in csv_files:
        print(f"Fichier: {file_path.name}")
        print(
                f"Taille : "
                f"{file_path.stat().st_size / 1024**2:.2f} Mio"
                )
        print(
                f"SHA256 : "
                f"{calculate_sha256(file_path)}"
        )



if __name__ == "__main__":
    main()