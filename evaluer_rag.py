"""Qualité du RAG : la bonne section de la politique arrive-t-elle dans le top 3 ?

Usage :   uv run evaluer_rag.py
Résultat : tableau affiché + fichier resultats_rag.md

Pour chaque question, on connaît la ou les sections qui contiennent la réponse.
  - hit@1 : la bonne section est en première position
  - hit@3 : la bonne section est dans les 3 premières (ce que renvoie l'outil)
"""
from outils import _charger_index

# (question, numéros de section acceptés)
QUESTIONS = [
    ("Combien coûte un bagage supplémentaire de 23 kg ?", {"5"}),
    ("Puis-je modifier mon billet Light ?", {"1", "2"}),
    ("Jusqu'à quand puis-je annuler mon billet ?", {"3"}),
    ("Mon vol est annulé, ai-je droit à un remboursement ?", {"4"}),
    ("À quelle heure ferme l'enregistrement ?", {"6"}),
    ("Puis-je voyager avec mon chat en cabine ?", {"8"}),
    ("Combien de miles gagne-t-on avec un billet Flex ?", {"10"}),
    ("Puis-je annuler ma réservation d'hôtel ?", {"9"}),
    ("Le billet peut-il être donné à un ami ?", {"7"}),
    ("Quel est le tarif pour un enfant de 6 ans ?", {"8"}),
]


def numero_section(titre: str) -> str:
    """« 5. Bagages » -> « 5 »"""
    return titre.split(".", 1)[0].strip()


def main():
    index = _charger_index()
    lignes = ["| # | Question | Attendu | Sections renvoyées | Rang | hit@1 | hit@3 |",
              "|---|---|---|---|---|---|---|"]
    hits1 = hits3 = 0
    for i, (question, attendues) in enumerate(QUESTIONS, 1):
        resultats = index.similarity_search(question, k=3)
        numeros = [numero_section(d.metadata.get("section", "?")) for d in resultats]
        rang = next((n for n, num in enumerate(numeros, 1) if num in attendues), None)
        h1, h3 = rang == 1, rang is not None
        hits1 += h1
        hits3 += h3
        lignes.append(
            f"| {i} | {question} | {'/'.join(sorted(attendues))} | "
            f"{', '.join(numeros)} | {rang or '-'} | {'oui' if h1 else 'non'} | "
            f"{'oui' if h3 else 'NON'} |")

    total = len(QUESTIONS)
    synthese = f"hit@1 : {hits1}/{total} ; hit@3 : {hits3}/{total}"
    tableau = "\n".join(lignes)
    with open("resultats_rag.md", "w", encoding="utf-8") as f:
        f.write("# Qualité du RAG\n\n" + tableau + f"\n\n**{synthese}**\n")
    print(tableau)
    print(f"\n{synthese}")
    print("Détails dans resultats_rag.md")


if __name__ == "__main__":
    main()
