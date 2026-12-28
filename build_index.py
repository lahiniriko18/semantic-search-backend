import faiss
import pandas as pd
from sentence_transformers import SentenceTransformer

from config import CLEAN_PATH, DOCUMENTS_PATH, INDEX_PATH, MODEL_NAME


def load_documents() -> pd.DataFrame:
    documents = pd.read_csv(DOCUMENTS_PATH)
    missing = {"id", "texte"} - set(documents.columns)
    if missing:
        raise ValueError(f"Colonnes absentes de {DOCUMENTS_PATH} : {sorted(missing)}")

    documents = documents.dropna(subset=["id", "texte"])
    documents["texte"] = documents["texte"].astype(str).str.strip()
    documents = documents[documents["texte"] != ""].drop_duplicates("texte")
    if documents.empty:
        raise ValueError(f"Aucun document à indexer dans {DOCUMENTS_PATH}")
    return documents


def main() -> None:
    documents = load_documents()
    model = SentenceTransformer(MODEL_NAME)
    embeddings = model.encode(
        documents["texte"].tolist(),
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    faiss.write_index(index, str(INDEX_PATH))
    documents.to_csv(CLEAN_PATH, index=False)
    print(f"{index.ntotal} documents indexés")


if __name__ == "__main__":
    main()
