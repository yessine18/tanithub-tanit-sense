"""Unit and synthetic integration tests for the intake XLSX/CSV ETL repair pipeline."""

from __future__ import annotations

import csv
import zipfile
from pathlib import Path

from scripts.clean_and_link_intake_catalog import (
    normalize_bool,
    normalize_famille,
    normalize_text,
    normalize_timestamp,
    parse_broken_json_fragments,
    parse_color_size,
    reconstruct_products,
    reconstruct_variations,
    run_etl,
)


def _build_minimal_xlsx(path: Path) -> None:
    """Create a minimal valid XLSX containing corrupted products & variations fixtures."""
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" '
        'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet2.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    wb_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheets>"
        '<sheet name="products_variations" sheetId="1" r:id="rId1"/>'
        '<sheet name="products" sheetId="2" r:id="rId2"/>'
        "</sheets>"
        "</workbook>"
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet2.xml"/>'
        "</Relationships>"
    )

    def col_letter(idx: int) -> str:
        res = ""
        n = idx + 1
        while n > 0:
            n, rem = divmod(n - 1, 26)
            res = chr(65 + rem) + res
        return res

    def esc(val: str) -> str:
        return (
            val.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    def make_sheet(rows: list[list[str]]) -> str:
        lines = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>',
        ]
        for r_idx, row in enumerate(rows, start=1):
            cells = []
            for c_idx, val in enumerate(row):
                if val != "":
                    ref = f"{col_letter(c_idx)}{r_idx}"
                    cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{esc(val)}</t></is></c>')
            lines.append(f'<row r="{r_idx}">{"".join(cells)}</row>')
        lines.append("</sheetData></worksheet>")
        return "".join(lines)

    v_header = [f"col{i}" for i in range(54)]
    v_row = [""] * 54
    v_row[0], v_row[1], v_row[2], v_row[3], v_row[4], v_row[5] = (
        "1001",
        "vdoc1",
        "4000001",
        "15.00",
        "25.00",
        "15.00",
    )
    v_row[8], v_row[9], v_row[17], v_row[18], v_row[19] = (
        "10",
        "INSTOCK",
        "46315.5",
        "46315.5",
        "46315.5",
    )
    v_row[23], v_row[24], v_row[26], v_row[27], v_row[36] = (
        "BLEU - M",
        "TAXABLE",
        "t",
        "NO",
        "4000001",
    )
    v_row[37:47] = [
        "{'CF'\": 4",
        " '\"ANL'\": 0",
        " '\"BLF'\": 10",
        " '\"qteREAS'\": 0",
        " '\"qteB2B_AV'\": 10",
        " '\"qteRetour'\": 0",
        " '\"stockVirtual111'\": 0",
        " '\"stockVirtual150'\": 10",
        " '\"stockPhysical111'\": 0",
        ' \'"stockPhysical150\'": 6}"',
    ]
    v_row[47:54] = ["2", "INHERIT", "t", "6", "10", "0", "0"]

    p_header = [f"pcol{i}" for i in range(67)]
    p_row = [""] * 67
    p_row[0], p_row[1], p_row[2], p_row[4], p_row[8], p_row[12] = (
        "501",
        "pdoc1",
        "PULL",
        "SKU-501",
        "UNISEX ",
        "A20",
    )
    p_row[16], p_row[18], p_row[19], p_row[20], p_row[21] = (
        "t",
        "25.00",
        "0.00",
        "15.00",
        "1.00",
    )
    p_row[22], p_row[23], p_row[24], p_row[32] = ("46315.5", "46315.5", "46315.5", "ACTIVE")
    p_row[50:54] = [
        "{'users'\": []",
        " '\"regions'\": []",
        " '\"countries'\": []",
        ' \'"customerGroups\'": []}"',
    ]
    p_row[54:67] = [
        "45900",
        "3",
        "45901",
        "X",
        "0",
        "t",
        "f",
        "12",
        "months",
        "",
        "f",
        "TRACKED",
        "45902",
    ]

    seed_row = [""] * 67
    seed_row[0], seed_row[1], seed_row[2], seed_row[4] = (
        "1200",
        "sdoc1",
        "Olive Oil",
        "SEED-MOON-EVOO-1L",
    )
    seed_row[15:20] = ["{'source'\":'\"https://ex.com'\"", '\'"pricing\'":\'"not published\'"}"']

    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", wb_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/worksheets/sheet1.xml", make_sheet([v_header, v_row]))
        zf.writestr("xl/worksheets/sheet2.xml", make_sheet([p_header, p_row, seed_row]))


def test_normalization_helpers() -> None:
    assert normalize_famille("UNISEX ") == "UNISEX"
    assert normalize_famille("unisexE") == "UNISEX"
    assert normalize_famille("Woman") == "WOMEN"
    assert normalize_famille("Teenager Homme") == "TEEN_MEN"
    assert normalize_bool("t") == "true"
    assert normalize_bool("f") == "false"
    assert normalize_timestamp("46315.5") == "2026-10-20 12:00:00"
    assert normalize_timestamp("2025-09-11 01:00:00") == "2025-09-11 01:00:00"
    assert parse_color_size("BLEU MARINE - XL") == ("BLEU MARINE", "XL")
    assert normalize_text("Line 1\nLine  2'\"quote") == 'Line 1 Line 2"quote'


def test_parse_broken_json_fragments() -> None:
    frags = [
        "{'CF'\": 4",
        " '\"ANL'\": 0",
        ' \'"stockPhysical150\'": 6}"',
    ]
    parsed = parse_broken_json_fragments(frags)
    assert parsed == {"CF": 4, "ANL": 0, "stockPhysical150": 6}


def test_reconstruct_products_quarantines_seed_and_unshifts_clean() -> None:
    row_ok = [""] * 67
    row_ok[0], row_ok[1], row_ok[2], row_ok[4], row_ok[8] = "10", "d10", "VEST", "SKU10", "Man"
    row_ok[18], row_ok[20], row_ok[32] = "49.90", "22.10", "ACTIVE"
    row_ok[50:54] = ["{'users'\": []", ' \'"regions\'": []}"', "", ""]
    row_ok[57], row_ok[65] = "STRAIGHT", "TRACKED"

    # Case A multi-line broken product reconstruction
    m_first = [
        "99",
        "d99",
        "SWEAT",
        "WOMEN",
        "SKU99",
        "Line 1",
    ] + [""] * 61
    m_mid = ["Line 2"] + [""] * 66
    tail_csv = ",".join(
        [
            "",
            "info",
            "SKU99",
            "Woman",
            "WOM",
            "HAUT",
            "SWEAT",
            "A01",
            "",
            "COTON",
            "",
            "t",
            "0.00",
            "59.90",
            "0.00",
            "25.00",
            "1.00",
            "2026-09-30 01:00:00",
            "2026-10-20 01:00:00",
            "2026-10-20 01:00:00",
            "",
            "",
            "en",
            "https://img/1.jpg",
            "",
            "",
            "f",
            "ACTIVE",
            "TAXABLE",
            "",
            "",
            "",
            "f",
            "f",
            "",
            "0",
            "t",
            "0.00",
            "0",
            "BOTH",
            "",
            "f",
            "f",
            "f",
            "f",
            "{'users'\": []",
        ]
    )
    m_last = [
        tail_csv,
        " '\"regions'\": []",
        " '\"countries'\": []",
        ' \'"customerGroups\'": []}"',
        "2025-09-01 00:00:00",
        "3",
        "",
        "WIDE LEG",
        "0",
        "t",
        "f",
        "12",
        "months",
        "",
        "f",
        "TRACKED",
        "2025-09-02 00:00:00",
    ] + [""] * 50

    row_seed = [""] * 67
    row_seed[0], row_seed[2], row_seed[4] = "1200", "Dates", "SEED-MOON-DATES"

    clean, seeds, multi_cnt = reconstruct_products([row_ok, m_first, m_mid, m_last, row_seed])
    assert len(clean) == 2
    assert len(seeds) == 1
    assert multi_cnt == 1
    assert clean[0]["famille"] == "MAN"
    assert clean[0]["cut"] == "STRAIGHT"
    assert clean[0]["inventory_policy"] == "TRACKED"
    assert clean[1]["famille"] == "WOMEN"
    assert clean[1]["cut"] == "WIDE LEG"
    assert clean[1]["long_desc"] == "Line 1 Line 2"
    assert clean[1]["prix_negoce_tnd"] == "25.00"
    assert seeds[0]["quarantine_reason"] == "TEST_SEED_CONTAMINATION"


def test_reconstruct_variations_50col_and_54col() -> None:
    v54 = [""] * 54
    v54[0], v54[1], v54[2], v54[3], v54[4], v54[5] = "1", "d1", "5001", "10.00", "20.00", "10.00"
    v54[8], v54[9], v54[23], v54[36] = "5", "INSTOCK", "NOIR - S", "5001"
    v54[37:47] = ["{'CF'\": 1", ' \'"stockPhysical150\'": 4}"'] + [""] * 8
    v54[47:54] = ["2", "INHERIT", "t", "4", "5", "0", "0"]

    v50 = [""] * 50
    v50[0], v50[1], v50[2], v50[3], v50[4], v50[5] = "2", "d2", "5002", "8.00", "15.00", "8.00"
    v50[8], v50[9], v50[23], v50[36] = "0", "OUTOFSTOCK", "BLANC - M", "5002"
    v50[37:44] = ["{'BLF'\": 0", ' \'"reference\'": \'"SKU10\'"}"'] + [""] * 5
    v50[44:47] = ["3", "INHERIT", "t"]

    res = reconstruct_variations([v54, v50])
    assert len(res) == 2
    assert res[0]["stock_physical_150"] == "4"
    assert res[0]["meta_cf"] == "1"
    assert res[1]["serie_type"] == "3"
    assert res[1]["meta_legacy_reference"] == "SKU10"


def test_end_to_end_run_etl_synthetic_fixture(tmp_path: Path) -> None:
    xlsx_file = tmp_path / "intake.xlsx"
    link_file = tmp_path / "links.csv"
    processed_dir = tmp_path / "processed"
    quarantine_dir = tmp_path / "quarantine"

    _build_minimal_xlsx(xlsx_file)
    with link_file.open("w", encoding="utf-8", newline="") as lf:
        writer = csv.writer(lf)
        writer.writerow(["id", "product_variation_id", "product_id", "product_variation_ord"])
        writer.writerow(["1", "1001", "501", "1"])

    stats = run_etl(xlsx_file, link_file, processed_dir, quarantine_dir)
    assert stats.clean_products_count == 1
    assert stats.quarantined_seed_products == 1
    assert stats.linked_variations_count == 1
    assert stats.orphan_variations_count == 0

    with (processed_dir / "catalog_products_variations_clean.csv").open(
        "r", encoding="utf-8-sig", newline=""
    ) as jf:
        rows = list(csv.DictReader(jf))
    assert len(rows) == 1
    assert rows[0]["parent_sku"] == "SKU-501"
    assert rows[0]["famille"] == "UNISEX"
    assert rows[0]["color"] == "BLEU"
    assert rows[0]["size"] == "M"
    assert rows[0]["stock_physical_150"] == "6"
    assert rows[0]["is_sellable_consistent"] == "true"
    assert rows[0]["data_quality_flags"] == "OK"
