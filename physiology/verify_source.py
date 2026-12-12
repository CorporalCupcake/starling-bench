"""Reconcile the saline challenge with the exact published JATS tables offline."""

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent


def fields(text: str) -> list[Decimal]:
    match = re.fullmatch(r"([−-]?[0-9.]+)\s*±\s*([0-9.]+)", text.strip())
    if not match:
        raise ValueError(f"not a mean and standard error: {text!r}")
    return [Decimal(value.replace("−", "-")) for value in match.groups()]


def check(document: dict[str, Any], xml: bytes) -> int:
    source = document["source"]
    if hashlib.sha256(xml).hexdigest() != source["source_sha256"]:
        raise ValueError("source bytes differ from the registered study")
    article = ET.fromstring(xml)
    for kind in ("pmid", "doi"):
        found = article.findall(f"./front/article-meta/article-id[@pub-id-type='{kind}']")
        if [item.text for item in found] != [source[kind]]:
            raise ValueError(f"study {kind} does not match")
    verified = 0
    for group in document["groups"]:
        label = group["table"]
        tables = article.findall(f"./body//table-wrap[@id='{label}']/table")
        if len(tables) != 1:
            raise ValueError(f"missing or duplicate table {label}")
        table = tables[0]
        titles = [" ".join("".join(c.itertext()).split()) for c in table.findall("./thead/tr/*")]
        if titles[1:4] != ["Before saline infusion", "After saline infusion", "Percentage change"]:
            raise ValueError(f"{label} has different columns")
        rows = [["".join(cell.itertext()).strip() for cell in row]
                for row in table.findall("./tbody/tr")]
        for signal in document["signals"]:
            key = signal["id"]
            match = [row for row in rows if row[0].partition(" ")[0] == signal["row"]]
            if len(match) != 1:
                raise ValueError(f"{label} has no unique {key} row")
            expected = [number for cell in match[0][1:4] for number in fields(cell)]
            if group["observed"][key] != expected:
                raise ValueError(f"{label} has different {key} data")
            verified += len(expected)
    return verified


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("article", type=Path)
    args = parser.parse_args()
    protocol = (ROOT / "protocols/saline-v1.json").read_bytes()
    document = json.loads(protocol, parse_float=Decimal)
    count = check(document, args.article.read_bytes())
    print(json.dumps({"protocol_sha256": hashlib.sha256(protocol).hexdigest(),
                      "verified_fields": count}))


if __name__ == "__main__":
    main()
