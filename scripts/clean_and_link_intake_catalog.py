"""ETL pipeline to repair, normalize, and link raw TanitHub/ZEN intake exports.

Reads:
    - data/intake/products + variations.xlsx (sheets: products, products_variations)
    - data/intake/product_variations_parent_product_lnk.csv

Produces:
    - data/processed/products_clean.csv
    - data/processed/products_variations_clean.csv
    - data/processed/catalog_products_variations_clean.csv
    - data/quarantine/zen_quarantine_records.csv
"""

from __future__ import annotations

import csv
import json
import re
import zipfile
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

FAMILLE_SYNONYMS: dict[str, str] = {
    "MAN": "MAN",
    "WOMEN": "WOMEN",
    "WOMAN": "WOMEN",
    "TEEN MAN": "TEEN_MEN",
    "TEEN MEN": "TEEN_MEN",
    "TEENAGER HOMME": "TEEN_MEN",
    "TEEN WOMEN": "TEEN_WOMEN",
    "TEENAGER FEMME": "TEEN_WOMEN",
    "KID BOY": "KID_BOY",
    "KID GIRL": "KID_GIRL",
    "BABY BOY": "BABY_BOY",
    "UNISEX": "UNISEX",
    "UNISEXE": "UNISEX",
    "FOURNITURE": "FOURNITURE",
    "UNDEFINED": "UNDEFINED",
    "": "UNDEFINED",
}

PRODUCT_SCHEMA_COLS = [
    "id",
    "document_id",
    "title",
    "short_desc",
    "sku",
    "long_desc",
    "add_info",
    "slug",
    "famille",
    "gamme",
    "groupe",
    "ligne",
    "fournisseur",
    "ean_13",
    "compositions",
    "details",
    "in_stock",
    "poids",
    "current_price",
    "prix_achat_ht",
    "prix_negoce",
    "min_order_quantity",
    "created_at",
    "updated_at",
    "published_at",
    "created_by_id",
    "updated_by_id",
    "locale",
    "seo_title",
    "seo_description",
    "meta_keywords",
    "is_featured",
    "status",
    "tax_status",
    "tax_class",
    "shipping_class",
    "dimensions",
    "downloadable",
    "virtual",
    "purchase_note",
    "menu_order",
    "enable_reviews",
    "average_rating",
    "rating_count",
    "visibility",
    "promo_group",
    "out_of_stock",
    "hot",
    "best_selling",
    "new_arrival",
    "product_visibility",
    "supplier_b_2_b_date",
    "supplier_b_2_b_date_type",
    "injection_date",
    "cut",
    "stock_quantity",
    "refundable",
    "warranty_enabled",
    "warranty_duration",
    "warranty_duration_unit",
    "warranty_notes",
    "warranty_show_notes",
    "inventory_policy",
    "date_active_b_2_b",
]


@dataclass(frozen=True)
class ETLStats:
    """Summary counts produced by the intake cleaning and linkage pipeline."""

    raw_product_rows: int
    clean_products_count: int
    quarantined_seed_products: int
    reconstructed_multiline_products: int
    raw_variation_rows: int
    clean_variations_count: int
    linked_variations_count: int
    orphan_variations_count: int
    duplicate_sku_rows_count: int
    quarantine_audit_rows_count: int


def _col_ref_to_idx(col_letters: str) -> int:
    idx = 0
    for ch in col_letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def _guard_safe_xml(xml_bytes: bytes) -> None:
    """Reject XML documents declaring DTD/ENTITY tags to prevent XXE."""
    head = xml_bytes[:2048].upper()
    if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
        raise ValueError("Unsafe XML payload containing DOCTYPE or ENTITY declaration")


def _read_xlsx_sheets(xlsx_path: Path) -> dict[str, tuple[list[str], list[list[str]]]]:
    """Stream all sheets from an XLSX file without external dependencies."""
    sheets_data: dict[str, tuple[list[str], list[list[str]]]] = {}
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        rels_bytes = zf.read("xl/_rels/workbook.xml.rels")
        _guard_safe_xml(rels_bytes)
        rels_root = ET.fromstring(rels_bytes)
        rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels_root}

        wb_bytes = zf.read("xl/workbook.xml")
        _guard_safe_xml(wb_bytes)
        wb_root = ET.fromstring(wb_bytes)

        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            with zf.open("xl/sharedStrings.xml") as sfile:
                prefix = sfile.read(2048)
                _guard_safe_xml(prefix)
            with zf.open("xl/sharedStrings.xml") as sfile:
                for _, elem in ET.iterparse(sfile, events=("end",)):
                    if elem.tag == f"{{{NS_MAIN}}}si":
                        shared_strings.append(
                            "".join(t.text or "" for t in elem.iter(f"{{{NS_MAIN}}}t"))
                        )
                        elem.clear()

        for sheet_elem in wb_root.findall(f".//{{{NS_MAIN}}}sheet"):
            name = sheet_elem.attrib["name"]
            rid = sheet_elem.attrib[f"{{{NS_REL}}}id"]
            target = rel_map[rid]
            if not target.startswith("xl/"):
                target = "xl/" + target.lstrip("/")

            with zf.open(target) as xfile:
                _guard_safe_xml(xfile.read(2048))

            rows: list[list[str]] = []
            with zf.open(target) as xfile:
                for _, elem in ET.iterparse(xfile, events=("end",)):
                    if elem.tag == f"{{{NS_MAIN}}}row":
                        row_cells: dict[int, str] = {}
                        max_col = 0
                        for cell in elem.findall(f"{{{NS_MAIN}}}c"):
                            ref = cell.attrib.get("r", "")
                            match = re.match(r"([A-Z]+)(\d+)", ref)
                            col_idx = _col_ref_to_idx(match.group(1)) if match else 0
                            max_col = max(max_col, col_idx)
                            ctype = cell.attrib.get("t", "")
                            v_elem = cell.find(f"{{{NS_MAIN}}}v")
                            is_elem = cell.find(f"{{{NS_MAIN}}}is")
                            val = ""
                            if v_elem is not None and v_elem.text is not None:
                                val = (
                                    shared_strings[int(v_elem.text)]
                                    if ctype == "s"
                                    else v_elem.text
                                )
                            elif is_elem is not None:
                                val = "".join(t.text or "" for t in is_elem.iter(f"{{{NS_MAIN}}}t"))
                            row_cells[col_idx] = val
                        rows.append([row_cells.get(i, "") for i in range(max_col + 1)])
                        elem.clear()

            if rows:
                sheets_data[name] = (rows[0], rows[1:])
    return sheets_data


def normalize_timestamp(raw: str) -> str:
    """Convert Excel serial timestamps or SQL timestamps to YYYY-MM-DD HH:MM:SS."""
    val = raw.strip()
    if not val:
        return ""
    try:
        num = float(val)
        if 30000.0 < num < 70000.0:
            dt = datetime(1899, 12, 30) + timedelta(days=num)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        pass
    # Handle SQL strings with optional fractional seconds
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(val, fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    return val


def normalize_bool(raw: str) -> str:
    """Normalize 't'/'f' flags to 'true'/'false', or '' when absent."""
    val = raw.strip().lower()
    if val in {"t", "true", "1"}:
        return "true"
    if val in {"f", "false", "0"}:
        return "false"
    return ""


def normalize_text(raw: str) -> str:
    """Clean SQL/CSV quote escapes and flatten multiline strings onto single CSV lines."""
    if not raw:
        return ""
    cleaned = raw.replace("'\"", '"').replace("''", "'")
    cleaned = re.sub(r"[\r\n]+", " ", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    if cleaned.endswith('"') and cleaned.count('"') % 2 == 1:
        cleaned = cleaned[:-1].strip()
    return cleaned


def normalize_famille(raw: str) -> str:
    """Normalize inconsistent casing, whitespace, and FR/EN synonyms for product family."""
    key = re.sub(r"\s+", " ", raw.strip().upper())
    return FAMILLE_SYNONYMS.get(key, key)


def normalize_category_token(raw: str) -> str:
    """Normalize general categorical text (trim + collapse spaces + uppercase)."""
    return re.sub(r"\s+", " ", raw.strip().upper())


def parse_broken_json_fragments(fragments: list[str]) -> dict[str, Any]:
    """Repair malformed JSON blobs split across CSV columns with broken '\" escaping."""
    joined = ",".join(part for part in fragments if part != "").strip()
    if not joined:
        return {}
    if joined.endswith('"') and not joined.endswith('\\"'):
        joined = joined[:-1]
    if joined.startswith('"') and not joined.startswith('"{'):
        joined = joined[1:]
    fixed = joined.replace("'\"", '"').replace("''", "'").replace("'", '"')
    # Quote bare single-quoted keys if any remain
    try:
        parsed = json.loads(fixed)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def parse_color_size(description: str) -> tuple[str, str]:
    """Extract normalized color and size from variation 'COLOR - SIZE' strings."""
    cleaned = description.strip()
    if " - " in cleaned:
        color, size = cleaned.rsplit(" - ", 1)
        return color.strip().upper(), size.strip().upper()
    return cleaned.upper(), ""


def reconstruct_products(
    raw_rows: list[list[str]],
) -> tuple[list[dict[str, str]], list[dict[str, str]], int]:
    """Reconstruct shifted, multiline, and seed-contaminated rows in the products sheet."""
    groups: list[list[list[str]]] = []
    current: list[list[str]] = []
    for row in raw_rows:
        padded = row + [""] * max(0, 67 - len(row))
        if padded[0].isdigit():
            if current:
                groups.append(current)
            current = [padded]
        elif current:
            current.append(padded)
    if current:
        groups.append(current)

    clean_records: list[dict[str, str]] = []
    seed_records: list[dict[str, str]] = []
    reconstructed_count = 0

    for group in groups:
        first = group[0]
        if len(group) == 1 and "SEED-" in first[4]:
            # Seed agro-food test rows (IDs 1198..1208) injected with JSON details
            details_json = parse_broken_json_fragments(first[15:20])
            seed_records.append(
                {
                    "quarantine_source": "products",
                    "record_id": first[0],
                    "sku": first[4],
                    "title": normalize_text(first[2]),
                    "quarantine_reason": "TEST_SEED_CONTAMINATION",
                    "details": json.dumps(details_json, ensure_ascii=False),
                }
            )
            continue

        mapped_values: list[str]
        if len(group) == 1 and len(first) > 32 and first[32] in {"ACTIVE", "INACTIVE"}:
            # Standard un-split row shifted +3 cols after product_visibility [50..53]
            vis_json = json.dumps(parse_broken_json_fragments(first[50:54]), ensure_ascii=False)
            mapped_values = first[0:50] + [vis_json] + first[54:67]
        else:
            # Multiline corrupted apparel product
            reconstructed_count += 1
            last = group[-1]
            parsed_col0 = next(csv.reader([last[0]]))
            if len(parsed_col0) >= 46 and parsed_col0[0] == "":
                # Case A (37 products): cols [6..50] collapsed inside last[0] CSV string
                desc_chunks = [", ".join(x for x in first[5:] if x)]
                for mid in group[1:-1]:
                    desc_chunks.append(", ".join(x for x in mid if x))
                full_desc = normalize_text(" ".join(desc_chunks))
                vis_json = json.dumps(
                    parse_broken_json_fragments([parsed_col0[45]] + last[1:4]), ensure_ascii=False
                )
                mapped_values = (
                    first[0:5] + [full_desc] + parsed_col0[1:45] + [vis_json] + last[4:17]
                )
            else:
                # Case B (e.g., IDs 878, 743): find ACTIVE/INACTIVE anchor in last row
                status_idx = next(
                    (idx for idx, val in enumerate(last) if val in {"ACTIVE", "INACTIVE"}),
                    29,
                )
                add_info_idx = status_idx - 26
                desc_chunks = [", ".join(x for x in first[5:] if x)]
                for mid in group[1:-1]:
                    desc_chunks.append(", ".join(x for x in mid if x))
                desc_chunks.append(", ".join(x for x in last[:add_info_idx] if x))
                full_desc = normalize_text(" ".join(desc_chunks))
                vis_json = json.dumps(
                    parse_broken_json_fragments(last[add_info_idx + 44 : add_info_idx + 48]),
                    ensure_ascii=False,
                )
                mapped_values = (
                    first[0:5]
                    + [full_desc]
                    + last[add_info_idx : add_info_idx + 44]
                    + [vis_json]
                    + last[add_info_idx + 48 : add_info_idx + 61]
                )

        mapped_values += [""] * max(0, len(PRODUCT_SCHEMA_COLS) - len(mapped_values))
        raw_dict = dict(
            zip(PRODUCT_SCHEMA_COLS, mapped_values[: len(PRODUCT_SCHEMA_COLS)], strict=True)
        )

        clean_records.append(
            {
                "product_id": raw_dict["id"].strip(),
                "product_document_id": raw_dict["document_id"].strip(),
                "parent_sku": raw_dict["sku"].strip(),
                "title": normalize_text(raw_dict["title"]),
                "short_desc": normalize_text(raw_dict["short_desc"]),
                "long_desc": normalize_text(raw_dict["long_desc"]),
                "famille_raw": raw_dict["famille"],
                "famille": normalize_famille(raw_dict["famille"]),
                "gamme": normalize_category_token(raw_dict["gamme"]),
                "groupe": normalize_category_token(raw_dict["groupe"]),
                "ligne": normalize_category_token(raw_dict["ligne"]),
                "fournisseur": raw_dict["fournisseur"].strip().upper(),
                "compositions": normalize_text(raw_dict["compositions"]),
                "cut": (
                    ""
                    if normalize_category_token(raw_dict["cut"]) in {"", "X"}
                    else normalize_category_token(raw_dict["cut"])
                ),
                "status": raw_dict["status"].strip().upper(),
                "in_stock": normalize_bool(raw_dict["in_stock"]),
                "current_price_tnd": f"{float(raw_dict['current_price'] or 0):.2f}",
                "prix_negoce_tnd": f"{float(raw_dict['prix_negoce'] or 0):.2f}",
                "prix_achat_ht_tnd": f"{float(raw_dict['prix_achat_ht'] or 0):.2f}",
                "min_order_quantity": raw_dict["min_order_quantity"].strip() or "1",
                "stock_quantity_parent": raw_dict["stock_quantity"].strip() or "0",
                "inventory_policy": raw_dict["inventory_policy"].strip().upper(),
                "refundable": normalize_bool(raw_dict["refundable"]),
                "warranty_duration": raw_dict["warranty_duration"].strip(),
                "warranty_duration_unit": raw_dict["warranty_duration_unit"].strip(),
                "parent_image_url": raw_dict["seo_title"].strip(),
                "parent_secondary_image_url": raw_dict["seo_description"].strip(),
                "product_visibility_json": raw_dict["product_visibility"],
                "created_at": normalize_timestamp(raw_dict["created_at"]),
                "updated_at": normalize_timestamp(raw_dict["updated_at"]),
                "published_at": normalize_timestamp(raw_dict["published_at"]),
                "supplier_b2b_date": normalize_timestamp(raw_dict["supplier_b_2_b_date"]),
                "supplier_b2b_date_type": raw_dict["supplier_b_2_b_date_type"].strip(),
                "injection_date": normalize_timestamp(raw_dict["injection_date"]),
                "date_active_b2b": normalize_timestamp(raw_dict["date_active_b_2_b"]),
            }
        )

    return clean_records, seed_records, reconstructed_count


def reconstruct_variations(raw_rows: list[list[str]]) -> list[dict[str, str]]:
    """Repair shifted metadata/stock columns and extract typed attributes for variations."""
    sku_counts = Counter(r[2].strip() for r in raw_rows if len(r) > 2 and r[2].strip())
    clean_vars: list[dict[str, str]] = []

    for row in raw_rows:
        row_len = len(row)
        if row_len == 50:
            # Legacy 7-key metadata schema (`BLF`, `ean13`, `reference`, etc.)
            meta_dict = parse_broken_json_fragments(row[37:44])
            serie_type = row[44].strip()
            inv_policy = row[45].strip().upper()
            active = normalize_bool(row[46])
            p150 = str(meta_dict.get("stockPhysical150", ""))
            v150 = str(meta_dict.get("stockVirtual150", ""))
            p111 = str(meta_dict.get("stockPhysical111", ""))
            v111 = str(meta_dict.get("stockVirtual111", ""))
        else:
            padded = row + [""] * max(0, 54 - row_len)
            meta_dict = parse_broken_json_fragments(padded[37:47])
            serie_type = padded[47].strip()
            inv_policy = padded[48].strip().upper()
            active = normalize_bool(padded[49])
            p150 = padded[50].strip()
            v150 = padded[51].strip()
            p111 = padded[52].strip()
            v111 = padded[53].strip()

        color, size = parse_color_size(row[23] if len(row) > 23 else "")
        sku = row[2].strip()
        occ_count = sku_counts.get(sku, 1)

        reg_price = float(row[3] or 0)
        sale_price = float(row[4] or 0) if len(row) > 4 and row[4] != "" else None
        price_ht = float(row[5] or 0)

        clean_vars.append(
            {
                "variation_id": row[0].strip(),
                "variation_document_id": row[1].strip(),
                "variation_sku": sku,
                "ean_13": row[36].strip() if len(row) > 36 else sku,
                "is_duplicate_variation_sku": "true" if occ_count > 1 else "false",
                "variation_sku_occurrence_count": str(occ_count),
                "description_raw": row[23].strip(),
                "color": color,
                "size": size,
                "regular_price_tnd": f"{reg_price:.2f}",
                "sale_price_tnd": f"{sale_price:.2f}" if sale_price is not None else "",
                "price_ht_tnd": f"{price_ht:.2f}",
                "stock_quantity": row[8].strip() or "0",
                "stock_status": row[9].strip().upper(),
                "manage_stock": normalize_bool(row[26]),
                "backorders": row[27].strip().upper(),
                "tax_status": row[24].strip().upper(),
                "serie_type": serie_type,
                "inventory_policy": inv_policy,
                "variation_active": active,
                "stock_physical_150": p150,
                "stock_virtual_150": v150,
                "stock_physical_111": p111,
                "stock_virtual_111": v111,
                "meta_cf": str(meta_dict.get("CF", "")),
                "meta_anl": str(meta_dict.get("ANL", "")),
                "meta_blf": str(meta_dict.get("BLF", "")),
                "meta_qte_reas": str(meta_dict.get("qteREAS", "")),
                "meta_qte_b2b_av": str(meta_dict.get("qteB2B_AV", "")),
                "meta_qte_retour": str(meta_dict.get("qteRetour", "")),
                "meta_legacy_reference": str(meta_dict.get("reference", "")),
                "variation_image_url": row[34].strip() if len(row) > 34 else "",
                "variation_gallery_urls": row[35].strip() if len(row) > 35 else "",
                "created_at": normalize_timestamp(row[17]),
                "updated_at": normalize_timestamp(row[18]),
                "published_at": normalize_timestamp(row[19]),
            }
        )

    return clean_vars


def _build_quality_flags(var_rec: dict[str, str], prod_rec: dict[str, str] | None) -> list[str]:
    flags: list[str] = []
    if prod_rec is None:
        flags.append("ORPHAN_NO_PARENT_LINK")
    if var_rec["is_duplicate_variation_sku"] == "true":
        flags.append("DUPLICATE_VARIATION_SKU")

    serie = var_rec["serie_type"]
    if serie == "":
        flags.append("MISSING_SERIE_TYPE")
    else:
        try:
            if int(float(serie)) <= 0:
                flags.append("INVALID_SERIE_TYPE")
        except ValueError:
            flags.append("INVALID_SERIE_TYPE")

    reg = float(var_rec["regular_price_tnd"] or 0)
    sale = float(var_rec["sale_price_tnd"]) if var_rec["sale_price_tnd"] else 0.0
    if reg <= 0.0 or sale <= 0.0:
        flags.append("ZERO_OR_MISSING_PRICE")
    elif sale < reg:
        flags.append("SALE_BELOW_REGULAR")

    if var_rec["variation_active"] == "false" and var_rec["stock_status"] == "INSTOCK":
        flags.append("INACTIVE_VARIATION_INSTOCK")

    p150 = int(float(var_rec["stock_physical_150"] or 0))
    p111 = int(float(var_rec["stock_physical_111"] or 0))
    if var_rec["stock_status"] == "INSTOCK" and p150 == 0 and p111 == 0:
        flags.append("VIRTUAL_PIPELINE_STOCK_ONLY")

    if prod_rec is not None:
        if prod_rec["status"] == "INACTIVE" and var_rec["variation_active"] == "true":
            flags.append("INACTIVE_PARENT_ACTIVE_VARIATION")
        if prod_rec["status"] == "INACTIVE" and var_rec["stock_status"] == "INSTOCK":
            flags.append("INACTIVE_PARENT_INSTOCK_VARIATION")
        if abs(float(prod_rec["prix_negoce_tnd"] or 0) - reg) > 0.011:
            flags.append("PRICE_MISMATCH_PARENT_NEGOCE")

    return flags


def build_linked_variations(
    clean_variations: list[dict[str, str]],
    prod_by_id: dict[str, dict[str, str]],
    link_map: dict[str, tuple[str, str]],
    initial_quarantine: list[dict[str, str]] | None = None,
) -> tuple[list[dict[str, str]], list[dict[str, str]], int, int, int]:
    """Attach parent product FKs, sellability flags, and quarantine audit rows to variations."""
    enriched_vars: list[dict[str, str]] = []
    quarantine_rows: list[dict[str, str]] = list(initial_quarantine or [])
    linked_cnt = 0
    orphan_cnt = 0
    dup_sku_cnt = 0

    for var_rec in clean_variations:
        vid = var_rec["variation_id"]
        link_info = link_map.get(vid)
        parent_id = link_info[0] if link_info else ""
        ord_val = link_info[1] if link_info else ""
        prod_rec = prod_by_id.get(parent_id) if parent_id else None

        if prod_rec is not None:
            linked_cnt += 1
            link_status = "LINKED"
        else:
            orphan_cnt += 1
            link_status = "ORPHAN_UNLINKED"

        if var_rec["is_duplicate_variation_sku"] == "true":
            dup_sku_cnt += 1

        flags = _build_quality_flags(var_rec, prod_rec)
        if flags:
            critical = [
                flg
                for flg in flags
                if flg
                in {
                    "ORPHAN_NO_PARENT_LINK",
                    "INVALID_SERIE_TYPE",
                    "DUPLICATE_VARIATION_SKU",
                    "INACTIVE_PARENT_INSTOCK_VARIATION",
                    "INACTIVE_VARIATION_INSTOCK",
                }
            ]
            if critical:
                quarantine_rows.append(
                    {
                        "quarantine_source": "products_variations",
                        "record_id": vid,
                        "sku": var_rec["variation_sku"],
                        "title": prod_rec["title"] if prod_rec else var_rec["description_raw"],
                        "quarantine_reason": "|".join(critical),
                        "details": (
                            f"parent_id={parent_id or 'NONE'}; "
                            f"stock_qty={var_rec['stock_quantity']}; "
                            f"serie_type={var_rec['serie_type']}"
                        ),
                    }
                )

        p150 = int(float(var_rec.get("stock_physical_150") or 0))
        p111 = int(float(var_rec.get("stock_physical_111") or 0))
        is_sellable = (
            prod_rec is not None
            and prod_rec.get("status") == "ACTIVE"
            and var_rec.get("variation_active") == "true"
            and var_rec.get("stock_status") == "INSTOCK"
            and (p150 + p111) > 0
        )

        enriched_vars.append(
            {
                **var_rec,
                "parent_product_id": parent_id,
                "parent_product_document_id": prod_rec["product_document_id"] if prod_rec else "",
                "parent_link_status": link_status,
                "product_variation_ord": ord_val,
                "is_sellable_consistent": "true" if is_sellable else "false",
                "data_quality_flags": "|".join(flags) if flags else "OK",
            }
        )

    return enriched_vars, quarantine_rows, linked_cnt, orphan_cnt, dup_sku_cnt


def load_repaired_catalog(
    xlsx_path: Path,
    link_csv_path: Path,
) -> tuple[
    list[dict[str, str]], list[dict[str, str]], list[dict[str, str]], int, int, int, int, int, int
]:
    """Reconstruct and link products & variations in memory without writing intermediate CSVs."""
    sheets = _read_xlsx_sheets(xlsx_path)
    _, raw_products = sheets["products"]
    _, raw_variations = sheets["products_variations"]

    clean_products, seed_quarantine, reconstructed_cnt = reconstruct_products(raw_products)
    clean_variations = reconstruct_variations(raw_variations)
    prod_by_id = {rec["product_id"]: rec for rec in clean_products}

    with link_csv_path.open("r", encoding="utf-8-sig", newline="") as lf:
        link_map: dict[str, tuple[str, str]] = {
            row["product_variation_id"].strip(): (
                row["product_id"].strip(),
                row["product_variation_ord"].strip(),
            )
            for row in csv.DictReader(lf)
        }

    linked_variations, quarantine_rows, linked_cnt, orphan_cnt, _ = build_linked_variations(
        clean_variations, prod_by_id, link_map, seed_quarantine
    )
    return (
        clean_products,
        linked_variations,
        quarantine_rows,
        len(raw_products),
        len(seed_quarantine),
        reconstructed_cnt,
        len(raw_variations),
        linked_cnt,
        orphan_cnt,
    )


def run_etl(
    xlsx_path: Path,
    link_csv_path: Path,
    processed_dir: Path,
    quarantine_dir: Path,
) -> ETLStats:
    """Execute end-to-end cleaning, linking, validation, and CSV export."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    (
        clean_products,
        linked_variations,
        quarantine_rows,
        raw_prod_len,
        seed_cnt,
        reconstructed_cnt,
        raw_var_len,
        linked_cnt,
        orphan_cnt,
    ) = load_repaired_catalog(xlsx_path, link_csv_path)
    prod_by_id = {rec["product_id"]: rec for rec in clean_products}
    dup_sku_cnt = sum(1 for v in linked_variations if v["is_duplicate_variation_sku"] == "true")

    # Write clean normalized products
    products_out = processed_dir / "products_clean.csv"
    if clean_products:
        with products_out.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(clean_products[0].keys()))
            writer.writeheader()
            writer.writerows(clean_products)

    # Write clean normalized variations (with parent_product_id & quality flags included)
    variations_out = processed_dir / "products_variations_clean.csv"
    if linked_variations:
        with variations_out.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(linked_variations[0].keys()))
            writer.writeheader()
            writer.writerows(linked_variations)

    # Build unified joined catalog + quarantine audit register
    joined_rows: list[dict[str, str]] = []
    for var_rec in linked_variations:
        vid = var_rec["variation_id"]
        parent_id = var_rec["parent_product_id"]
        prod_rec = prod_by_id.get(parent_id) if parent_id else None
        link_status = var_rec["parent_link_status"]
        ord_val = var_rec["product_variation_ord"]
        is_sellable_str = var_rec["is_sellable_consistent"]
        flags_str = var_rec["data_quality_flags"]

        joined_rows.append(
            {
                "variation_id": vid,
                "variation_document_id": var_rec["variation_document_id"],
                "parent_product_id": parent_id,
                "parent_product_document_id": prod_rec["product_document_id"] if prod_rec else "",
                "parent_link_status": link_status,
                "product_variation_ord": ord_val,
                "parent_sku": prod_rec["parent_sku"] if prod_rec else "",
                "variation_sku": var_rec["variation_sku"],
                "ean_13": var_rec["ean_13"],
                "is_duplicate_variation_sku": var_rec["is_duplicate_variation_sku"],
                "variation_sku_occurrence_count": var_rec["variation_sku_occurrence_count"],
                "title": prod_rec["title"] if prod_rec else "",
                "famille_raw": prod_rec["famille_raw"] if prod_rec else "",
                "famille": prod_rec["famille"] if prod_rec else "",
                "gamme": prod_rec["gamme"] if prod_rec else "",
                "groupe": prod_rec["groupe"] if prod_rec else "",
                "ligne": prod_rec["ligne"] if prod_rec else "",
                "cut": prod_rec["cut"] if prod_rec else "",
                "fournisseur": prod_rec["fournisseur"] if prod_rec else "",
                "compositions": prod_rec["compositions"] if prod_rec else "",
                "color": var_rec["color"],
                "size": var_rec["size"],
                "short_desc": prod_rec["short_desc"] if prod_rec else "",
                "long_desc": prod_rec["long_desc"] if prod_rec else "",
                "parent_current_price_tnd": prod_rec["current_price_tnd"] if prod_rec else "",
                "parent_prix_negoce_tnd": prod_rec["prix_negoce_tnd"] if prod_rec else "",
                "variation_regular_price_tnd": var_rec["regular_price_tnd"],
                "variation_sale_price_tnd": var_rec["sale_price_tnd"],
                "variation_price_ht_tnd": var_rec["price_ht_tnd"],
                "min_order_quantity": prod_rec["min_order_quantity"] if prod_rec else "",
                "serie_type": var_rec["serie_type"],
                "parent_status": prod_rec["status"] if prod_rec else "",
                "variation_active": var_rec["variation_active"],
                "stock_status": var_rec["stock_status"],
                "is_sellable_consistent": is_sellable_str,
                "inventory_policy": var_rec["inventory_policy"],
                "stock_quantity": var_rec["stock_quantity"],
                "stock_physical_150": var_rec["stock_physical_150"],
                "stock_virtual_150": var_rec["stock_virtual_150"],
                "stock_physical_111": var_rec["stock_physical_111"],
                "stock_virtual_111": var_rec["stock_virtual_111"],
                "meta_cf": var_rec["meta_cf"],
                "meta_anl": var_rec["meta_anl"],
                "meta_blf": var_rec["meta_blf"],
                "meta_qte_reas": var_rec["meta_qte_reas"],
                "meta_qte_b2b_av": var_rec["meta_qte_b2b_av"],
                "meta_qte_retour": var_rec["meta_qte_retour"],
                "parent_created_at": prod_rec["created_at"] if prod_rec else "",
                "parent_updated_at": prod_rec["updated_at"] if prod_rec else "",
                "variation_created_at": var_rec["created_at"],
                "variation_updated_at": var_rec["updated_at"],
                "supplier_b2b_date": prod_rec["supplier_b2b_date"] if prod_rec else "",
                "injection_date": prod_rec["injection_date"] if prod_rec else "",
                "date_active_b2b": prod_rec["date_active_b2b"] if prod_rec else "",
                "parent_image_url": prod_rec["parent_image_url"] if prod_rec else "",
                "variation_image_url": var_rec["variation_image_url"],
                "data_quality_flags": flags_str,
            }
        )

    joined_out = processed_dir / "catalog_products_variations_clean.csv"
    if joined_rows:
        with joined_out.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(joined_rows[0].keys()))
            writer.writeheader()
            writer.writerows(joined_rows)

    quarantine_out = quarantine_dir / "zen_quarantine_records.csv"
    if quarantine_rows:
        with quarantine_out.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(quarantine_rows[0].keys()))
            writer.writeheader()
            writer.writerows(quarantine_rows)

    return ETLStats(
        raw_product_rows=raw_prod_len,
        clean_products_count=len(clean_products),
        quarantined_seed_products=seed_cnt,
        reconstructed_multiline_products=reconstructed_cnt,
        raw_variation_rows=raw_var_len,
        clean_variations_count=len(linked_variations),
        linked_variations_count=linked_cnt,
        orphan_variations_count=orphan_cnt,
        duplicate_sku_rows_count=dup_sku_cnt,
        quarantine_audit_rows_count=len(quarantine_rows),
    )


def main() -> None:
    """CLI entrypoint for running the intake cleaning & linkage pipeline."""
    root = Path(__file__).resolve().parent.parent
    stats = run_etl(
        xlsx_path=root / "data" / "intake" / "products + variations.xlsx",
        link_csv_path=root / "data" / "intake" / "product_variations_parent_product_lnk.csv",
        processed_dir=root / "data" / "processed",
        quarantine_dir=root / "data" / "quarantine",
    )
    print(json.dumps(stats.__dict__, indent=2))


if __name__ == "__main__":
    main()
