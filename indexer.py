"""Lot 1 : découpe la politique par section et l'indexe dans Chroma."""
import re
import shutil
from pathlib import Path

from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

POLITIQUE = Path("data/politique_carthage_air.md")
CHROMA_DIR = "chroma_db"
MODELE = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def get_embeddings():
    return HuggingFaceEmbeddings(model_name=MODELE)


def detecter_niveau(texte: str) -> str:
    """Retourne '#' ou '##' selon le niveau des titres '1. ...'."""
    m = re.search(r"^(#{1,3})\s*1\.\s", texte, flags=re.MULTILINE)
    return m.group(1) if m else "##"


def main():
    texte = POLITIQUE.read_text(encoding="utf-8")
    niveau = detecter_niveau(texte)
    print(f"Niveau de titre des sections : {niveau}")

    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[(niveau, "section")],
        strip_headers=False,  # on garde le titre dans le texte pour pouvoir le citer
    )
    docs = splitter.split_text(texte)

    # On ne garde que les vraies sections numérotées (pas le titre du document)
    docs = [d for d in docs if re.match(r"^\d+\.", d.metadata.get("section", ""))]
    print(f"{len(docs)} sections trouvées")
    for d in docs:
        print("  -", d.metadata["section"])

    # Reconstruction propre de l'index (évite les doublons si on relance)
    shutil.rmtree(CHROMA_DIR, ignore_errors=True)
    Chroma.from_documents(docs, get_embeddings(), persist_directory=CHROMA_DIR)
    print("Index créé dans", CHROMA_DIR)


if __name__ == "__main__":
    main()