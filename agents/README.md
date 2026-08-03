# doc-fields

CLI для получения описаний полей из листа `Xpath` документации СЭМД.
Работает без сторонних библиотек.

Синхронизация окружения из корня проекта:

```bash
.venv/bin/uv sync
```

Запуск из корня проекта:

```bash
.venv/bin/uv run doc-fields header recordTarget
.venv/bin/uv run doc-fields body CONSILIUM
.venv/bin/uv run pytest
```

По умолчанию используется документ с OID `1.2.643.5.1.13.13.15.148` из
`agents/doc_fields/documents`. Можно указать OID документа или конкретной редакции:

```bash
.venv/bin/uv run doc-fields \
  --oid 1.2.643.5.1.13.13.15.148.1 \
  body CONSILIUM
```

При необходимости файл можно указать напрямую через `--source`:

```bash
.venv/bin/uv run doc-fields \
  --source docs/307/1.2.643.5.1.13.13.15.148-1.2.643.5.1.13.13.15.148.1/xpath/Протокол\ консилиума\ врачей.xlsx \
  body CONSILIUM
```

Заголовок выбирается по первому тегу после `ClinicalDocument`, например
`recordTarget`, `author` или `documentationOf`. Секция тела выбирается по её
коду в верхнем регистре, например `CONSILIUM`, `DGN` или `DOCINFO`.
