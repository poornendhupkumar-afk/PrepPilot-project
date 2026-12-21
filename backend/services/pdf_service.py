import io
import re
import zlib


def _unescape_pdf_literal(raw: bytes) -> str:
    out = bytearray()
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch == 92 and i + 1 < n:
            nxt = raw[i + 1]
            mapping = {
                ord("n"): 10,
                ord("r"): 13,
                ord("t"): 9,
                ord("b"): 8,
                ord("f"): 12,
                ord("("): 40,
                ord(")"): 41,
                ord("\\"): 92,
            }
            if nxt in mapping:
                out.append(mapping[nxt])
                i += 2
                continue
            if 48 <= nxt <= 55:
                oct_digits = raw[i + 1 : i + 4]
                m = re.match(rb"[0-7]{1,3}", oct_digits)
                if m:
                    out.append(int(m.group(0), 8) & 0xFF)
                    i += 1 + len(m.group(0))
                    continue
            i += 2
            continue
        out.append(ch)
        i += 1
    return out.decode("latin-1", errors="ignore")


def _extract_text_from_pdf_stream(stream_bytes: bytes) -> list[str]:
    chunks: list[str] = []
    for bt_match in re.finditer(rb"BT(.*?)ET", stream_bytes, flags=re.DOTALL):
        block = bt_match.group(1)
        for tok in re.finditer(
            rb"\(((?:\\.|[^\\()])*)\)\s*Tj|\[(.*?)\]\s*TJ|<([0-9A-Fa-f\s]+)>\s*Tj",
            block,
            flags=re.DOTALL,
        ):
            if tok.group(1) is not None:
                text = _unescape_pdf_literal(tok.group(1)).strip()
                if text:
                    chunks.append(text)
            elif tok.group(2) is not None:
                inner = tok.group(2)
                tj_parts: list[str] = []
                for lit in re.finditer(rb"\(((?:\\.|[^\\()])*)\)", inner):
                    text = _unescape_pdf_literal(lit.group(1))
                    if text:
                        tj_parts.append(text)
                joined = "".join(tj_parts).strip()
                if joined:
                    chunks.append(joined)
            elif tok.group(3) is not None:
                hex_str = re.sub(rb"\s+", b"", tok.group(3))
                if len(hex_str) % 2 == 0:
                    try:
                        decoded = bytes.fromhex(hex_str.decode("ascii")).decode("utf-16-be", errors="ignore")
                        if not decoded.isprintable():
                            decoded = bytes.fromhex(hex_str.decode("ascii")).decode("latin-1", errors="ignore")
                        if decoded.strip():
                            chunks.append(decoded.strip())
                    except Exception:
                        pass
    return chunks


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> tuple[str, str | None]:
    if not pdf_bytes or not pdf_bytes.lstrip()[:5].startswith(b"%PDF-"):
        return "", "Uploaded file is not a valid PDF document."

    try:
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        pages = []
        for page in reader.pages[:20]:
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append(txt)
        extracted = "\n\n".join(pages).strip()
        if extracted:
            return extracted, None
    except ImportError:
        pass
    except Exception:
        pass

    collected: list[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, flags=re.DOTALL):
        raw_stream = match.group(1)
        candidates = [raw_stream]
        for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
            try:
                decompressed = zlib.decompress(raw_stream, wbits)
                candidates.insert(0, decompressed)
                break
            except Exception:
                continue
        for candidate in candidates:
            if b"BT" in candidate and (b"Tj" in candidate or b"TJ" in candidate):
                collected.extend(_extract_text_from_pdf_stream(candidate))
                break

    cleaned_lines = []
    for line in collected:
        norm = re.sub(r"\s+", " ", line).strip()
        if norm and any(ch.isalnum() for ch in norm):
            cleaned_lines.append(norm)

    text = "\n".join(cleaned_lines).strip()
    if len(text) < 20:
        return (
            "",
            "Could not extract readable text from this PDF (it may be a scanned image PDF). "
            "Export a text-based PDF or paste your resume text directly.",
        )
    return text, None
