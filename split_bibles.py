#!/usr/bin/env python3
"""
Split Bible versions into notebooks fitting these rules:
- Maximum 500,000 words per source document
- Up to 50 sources per notebook
Output: 8 .txt files (2 per Bible version)
"""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

MAX_WORDS = 500_000
MAX_SOURCES = 50

BIBLE_DIR = Path("/home/vinilouz/Projetos/Bible")
OUTPUT_DIR = BIBLE_DIR / "notebooks"

VERSIONS = {
    "pt_nvi": "pt_nvi.json",
    "pt_aa": "pt_aa.json", 
    "en_kjv": "en_kjv.json",
    "pt_acf": "acf.xml",
}

ABBREV_MAP = {
    'Gen': 'gn', 'Exod': 'ex', 'Lev': 'lv', 'Num': 'nm', 'Deut': 'dt',
    'Josh': 'js', 'Judg': 'jz', 'Ruth': 'rt', '1Sam': '1sm', '2Sam': '2sm',
    '1Kgs': '1rs', '2Kgs': '2rs', '1Chr': '1cr', '2Chr': '2cr',
    'Ezra': 'ed', 'Neh': 'ne', 'Esth': 'et', 'Job': 'jó',
    'Ps': 'sl', 'Prov': 'pv', 'Eccl': 'ec', 'Song': 'ct',
    'Isa': 'is', 'Jer': 'jr', 'Lam': 'lm', 'Ezek': 'ez', 'Dan': 'dn',
    'Hos': 'os', 'Joel': 'jl', 'Amos': 'am', 'Obad': 'ob', 'Jonah': 'jn',
    'Mic': 'mq', 'Nah': 'na', 'Hab': 'hc', 'Zeph': 'sf', 'Hag': 'ag',
    'Zech': 'zc', 'Mal': 'ml',
    'Matt': 'mt', 'Mark': 'mc', 'Luke': 'lc', 'John': 'jo', 'Acts': 'atos',
    'Rom': 'rm', '1Cor': '1co', '2Cor': '2co', 'Gal': 'gl', 'Eph': 'ef',
    'Phil': 'fp', 'Col': 'cl', '1Thess': '1ts', '2Thess': '2ts',
    '1Tim': '1tm', '2Tim': '2tm', 'Titus': 'tt', 'Phlm': 'fm',
    'Heb': 'hb', 'Jas': 'tg', '1Pet': '1pe', '2Pet': '2pe',
    '1John': '1jo', '2John': '2jo', '3John': '3jo', 'Jude': 'jd', 'Rev': 'ap'
}

def count_words(books):
    total = 0
    for book in books:
        for chapter in book["chapters"]:
            for verse in chapter:
                total += len(verse.split())
    return total

def load_json(filepath):
    with open(filepath, "r", encoding="utf-8-sig") as f:
        return json.load(f)

def load_acf_xml(filepath):
    tree = ET.parse(filepath)
    root = tree.getroot()
    ns = {'osis': 'http://www.bibletechnologies.net/2003/OSIS/namespace'}
    
    books = []
    for elem in root.iter():
        if elem.attrib.get('type') == 'book':
            osis_id = elem.attrib.get('osisID')
            abbrev = ABBREV_MAP.get(osis_id, osis_id.lower())
            
            chapters = []
            for chapter_div in elem.findall('osis:chapter', ns):
                chapter = []
                for verse in chapter_div.findall('osis:verse', ns):
                    text = verse.text or ""
                    if text.strip():
                        chapter.append(text)
                if chapter:
                    chapters.append(chapter)
            
            if not chapters:
                for chapter_div in elem.findall('.//{http://www.bibletechnologies.net/2003/OSIS/namespace}chapter'):
                    chapter = []
                    for verse in chapter_div.findall('.//{http://www.bibletechnologies.net/2003/OSIS/namespace}verse'):
                        text = verse.text or ""
                        if text.strip():
                            chapter.append(text)
                    if chapter:
                        chapters.append(chapter)
            
            if not chapters or all(not c for c in chapters):
                chapters = []
                for child in elem:
                    if child.tag.endswith('}chapter') or child.tag == 'chapter':
                        chapter = []
                        for v in child:
                            text = v.text or ""
                            if text.strip():
                                chapter.append(text)
                        if chapter:
                            chapters.append(chapter)
            
            chapters = [c for c in chapters if c]
            books.append({"abbrev": abbrev, "osisID": osis_id, "chapters": chapters})
    
    return books

def books_to_text(books):
    """Convert books array to plain text format."""
    lines = []
    
    for book in books:
        book_name = book.get("abbrev", "unknown")
        lines.append(f"\n=== {book_name.upper()} ===\n")
        
        for ch_idx, chapter in enumerate(book["chapters"], 1):
            lines.append(f"\n--- {book_name} {ch_idx} ---\n")
            
            for v_idx, verse in enumerate(chapter, 1):
                # Format: verse_number text
                lines.append(f"{v_idx} {verse}")
    
    return "\n".join(lines)

def count_words_text(text):
    """Count words from text - more accurate."""
    return len(text.split())

def split_books(books, max_words=MAX_WORDS, max_sources=MAX_SOURCES):
    notebooks = []
    current = []
    current_words = 0
    
    for book in books:
        book_text = books_to_text([book])
        book_words = count_words_text(book_text)
        
        # Use lower threshold to account for count variation
        safe_max = max_words - 5000  # 495K safe limit
        
        exceeds_words = current_words + book_words > safe_max
        exceeds_sources = len(current) >= max_sources
        
        if exceeds_words or exceeds_sources:
            if current:
                notebooks.append(current)
            current = [book]
            current_words = book_words
        else:
            current.append(book)
            current_words += book_words
    
    if current:
        notebooks.append(current)
    
    return notebooks

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Clean output dir
    for f in OUTPUT_DIR.glob("*.json"):
        f.unlink()
    for f in OUTPUT_DIR.glob("*.txt"):
        f.unlink()
    
    print(f"Output: {OUTPUT_DIR}")
    print(f"Max: {MAX_WORDS:,} words, {MAX_SOURCES} books per file\n")
    
    for version, filename in VERSIONS.items():
        filepath = BIBLE_DIR / filename
        
        if not filepath.exists():
            print(f"Skipping {version}: not found")
            continue
        
        # Load
        if filename.endswith('.xml'):
            books = load_acf_xml(filepath)
        else:
            books = load_json(filepath)
        
        total_words = count_words(books)
        
        # Split
        groups = split_books(books)
        
        print(f"{version}: {len(books)} books, {total_words:,} words → {len(groups)} files")
        
        # Save EACH group as .txt
        for i, group in enumerate(groups, 1):
            words = count_words(group)
            outfile = OUTPUT_DIR / f"{version}_notebook_{i}.txt"
            
            text_content = books_to_text(group)
            with open(outfile, "w", encoding="utf-8") as f:
                f.write(text_content)
            
            print(f"  → {outfile.name}: {len(group)} books, {words:,} words")
    
    print("\nDone! 8 .txt files created.")

if __name__ == "__main__":
    main()