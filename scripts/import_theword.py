#!/usr/bin/env python3
"""CLI para importar módulos theWord (.ont e .twm) individualmente ou em lote de uma pasta."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.database import DEFAULT_DB_PATH, init_db  # noqa: E402
from app.importer import import_ont_file, import_twm_file  # noqa: E402
from app.seed_data import seed_all_reference_data  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Importa Bíblias (.ont) e estudos (.twm) do theWord para o Projeto Escrituras."
    )
    parser.add_argument("paths", nargs="*", help="Arquivos .ont/.twm ou diretórios contendo módulos.")
    parser.add_argument("--index", type=Path, required=True, help="Caminho para index.zip ou index.ont (31.102 versículos).")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Caminho do banco SQLite destino.")
    parser.add_argument("--default-code", type=str, default="ARC1911", help="Código da Bíblia padrão.")
    parser.add_argument("--seed", action="store_true", help="Popula temas bíblicos, léxico e comentários clássicos livres.")
    args = parser.parse_args()

    init_db(args.db)

    files_to_import: list[Path] = []
    for raw in args.paths:
        p = Path(raw)
        if p.is_dir():
            files_to_import.extend(sorted(p.rglob("*.ont")))
            files_to_import.extend(sorted(p.rglob("*.twm")))
        elif p.is_file():
            files_to_import.append(p)
        else:
            print(f"[AVISO] Caminho não encontrado: {p}", file=sys.stderr)

    for fpath in files_to_import:
        if fpath.name.lower() == "index.ont":
            continue
        try:
            if fpath.suffix.lower() == ".ont":
                is_def = args.default_code.lower() in fpath.name.lower()
                code_override = args.default_code if is_def else None
                res = import_ont_file(
                    fpath,
                    index_source=args.index,
                    db_path=args.db,
                    version_code_override=code_override,
                    is_default=is_def,
                )
                print(
                    f"[BÍBLIA] {res['code']} ({res['title']}): "
                    f"{res['verses']} versículos, {res['footnotes']} notas, {res['cross_references']} refs cruzadas."
                )
            elif fpath.suffix.lower() == ".twm":
                res = import_twm_file(fpath, db_path=args.db)
                print(f"[{res['module_type'].upper()}] {res['code']} ({res['title']}): {res['entries']} entradas.")
        except Exception as exc:
            print(f"[ERRO] {fpath.name}: {exc}", file=sys.stderr)

    if args.seed:
        stats = seed_all_reference_data(args.db)
        print(
            f"[REFERÊNCIA] {stats['books']} livros, {stats['topics']} temas, "
            f"{stats['lexicon']} termos no léxico, {stats['modules']} módulos de estudo."
        )


if __name__ == "__main__":
    main()
