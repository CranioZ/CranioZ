#!/usr/bin/env python
"""Visual debugging script for the Unified Import Objects dialog.

Usage:
    uv run python scripts/debug/dialogs/import_objects/visual_debug_import_objects_dialog.py
    uv run python scripts/debug/dialogs/import_objects/visual_debug_import_objects_dialog.py \
        --lang en --theme light
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure src is on sys.path when invoked directly.
_REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(_REPO_ROOT / "src"))

from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

from cranioz.__main__ import _build_import_registry  # noqa: E402
from cranioz.application.importing.contracts import ProjectId  # noqa: E402
from cranioz.infrastructure.i18n.catalog_loader import CatalogLoader  # noqa: E402
from cranioz.infrastructure.i18n.catalog_registry import (  # noqa: E402
    TranslationCatalogRegistry,
)
from cranioz.infrastructure.i18n.instance import (  # noqa: E402
    configure as configure_translation,
)
from cranioz.infrastructure.i18n.translation_service import (  # noqa: E402
    CatalogTranslationService,
)
from cranioz.ui.dialogs.import_objects.import_objects_dialog import ImportObjectsDialog  # noqa: E402
from cranioz.ui.theme.compiler import ThemeCompiler  # noqa: E402
from cranioz.ui.theme.tokens import DARK_TOKENS, LIGHT_TOKENS  # noqa: E402


def _build_translation_service(language: str) -> CatalogTranslationService:
    translations_root = _REPO_ROOT / "src" / "cranioz" / "translations"
    loader = CatalogLoader(translations_root)
    registry = TranslationCatalogRegistry(loader)
    service = CatalogTranslationService(registry, language=language)
    configure_translation(service)
    return service


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect the ImportObjectsDialog visually.")
    parser.add_argument(
        "--lang",
        default="pt-BR",
        choices=("pt-BR", "en"),
        help="UI language for the dialog (default: pt-BR).",
    )
    parser.add_argument(
        "--theme",
        default="dark",
        choices=("dark", "light"),
        help="Theme tokens to apply (default: dark).",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()

    QApplication(sys.argv)
    tokens = DARK_TOKENS if args.theme == "dark" else LIGHT_TOKENS
    compiler = ThemeCompiler()
    compiler.apply(compiler.compile(tokens))

    translation_service = _build_translation_service(args.lang)
    import_registry = _build_import_registry()

    dialog = ImportObjectsDialog(
        project_id=ProjectId("debug-project"),
        registry=import_registry,
        translation_service=translation_service,
    )

    if dialog.exec() != QDialog.DialogCode.Accepted:
        print("Dialog cancelled.")
        return 0

    result = dialog.request()
    if result is None:
        print("Dialog was accepted without producing an import request.", file=sys.stderr)
        return 1

    definition = import_registry.definition(result.context.category, result.context.subcategory)
    print("ImportRequest produced:")
    print(f"  category:     {result.context.category}")
    print(f"  subcategory:  {result.context.subcategory}")
    print(f"  origin:       {result.source.origin}")
    print(f"  structure:    {result.source.structure}")
    print(f"  paths:        {result.source.paths}")
    print(f"  default_tags: {definition.default_tags}")
    print(f"  origins:      {definition.origins}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
