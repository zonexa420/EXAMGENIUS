import hashlib
import io
import random
import re
from collections.abc import Callable
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.errors import PdfReadError


MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 100
MAX_EXTRACTED_CHARACTERS = 250_000
_DEFINITION_PATTERN = re.compile(
    r"^(?P<term>[^,:;.!?]{2,70}?)\s+"
    r"(?P<connector>is defined as|refers to|consists of|is called|means|is|are)\s+"
    r"(?P<definition>[^.!?]{12,240})[.!?]?$",
    re.IGNORECASE,
)


class PDFExtractionError(ValueError):
    """A PDF could not be safely read as text."""


class InsufficientSourceContentError(ValueError):
    """The notes do not contain enough distinct definitions for the request."""

    def __init__(self, available_count: int, requested_count: int):
        self.available_count = available_count
        self.requested_count = requested_count
        super().__init__(
            f"The notes support {available_count} distinct question(s), "
            f"but {requested_count} were requested. Add more definition-rich notes."
        )


@dataclass(frozen=True)
class ExtractedPDF:
    filename: str
    text: str
    page_count: int
    sha256: str


def extract_pdf_text(
    filename: str,
    pdf_bytes: bytes,
    *,
    max_bytes: int = MAX_PDF_BYTES,
    max_pages: int = MAX_PDF_PAGES,
    max_characters: int = MAX_EXTRACTED_CHARACTERS,
) -> ExtractedPDF:
    if not filename.lower().endswith(".pdf"):
        raise PDFExtractionError("Upload a file with a .pdf extension.")
    if not pdf_bytes:
        raise PDFExtractionError("The uploaded file is empty.")
    if len(pdf_bytes) > max_bytes:
        raise PDFExtractionError(
            f"The PDF is larger than the {max_bytes // (1024 * 1024)} MB upload limit."
        )
    if b"%PDF-" not in pdf_bytes[:1024]:
        raise PDFExtractionError("The file does not have a valid PDF signature.")

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes), strict=False)
        if reader.is_encrypted:
            raise PDFExtractionError(
                "This PDF is password-protected. Upload an unlocked copy."
            )
        if not reader.pages:
            raise PDFExtractionError("The PDF contains no readable pages.")
        if len(reader.pages) > max_pages:
            raise PDFExtractionError(
                f"The PDF has {len(reader.pages)} pages; the limit is {max_pages}."
            )
        page_text = []
        character_count = 0
        for page in reader.pages:
            text = page.extract_text() or ""
            remaining = max_characters - character_count
            if len(text) > remaining:
                raise PDFExtractionError(
                    f"The PDF contains more than {max_characters:,} extractable characters."
                )
            page_text.append(text)
            character_count += len(text)
    except PDFExtractionError:
        raise
    except (PdfReadError, ValueError) as error:
        raise PDFExtractionError(
            "The PDF could not be read. It may be damaged or use unsupported encryption."
        ) from error

    text = "\n".join(page_text).strip()
    if not text:
        raise PDFExtractionError(
            "No selectable text was found. This may be a scanned PDF; OCR is not available."
        )
    return ExtractedPDF(
        filename=filename,
        text=text,
        page_count=len(reader.pages),
        sha256=hashlib.sha256(pdf_bytes).hexdigest(),
    )


def _extract_definitions(text: str) -> list[dict[str, str]]:
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    definitions = []
    seen_terms = set()
    seen_definitions = set()
    for sentence in sentences:
        sentence = " ".join(sentence.split()).strip(" \t-•")
        if not sentence or len(sentence) > 350:
            continue
        match = _DEFINITION_PATTERN.fullmatch(sentence)
        if not match:
            continue
        term = match.group("term").strip().strip('"\'')
        term = re.sub(r"^(?:the|a|an)\s+", "", term, flags=re.IGNORECASE)
        definition = match.group("definition").strip().strip(" ,;:")
        normalized_term = term.casefold()
        normalized_definition = definition.casefold()
        if (
            len(term) < 2
            or len(definition) < 12
            or normalized_term in seen_terms
            or normalized_definition in seen_definitions
        ):
            continue
        seen_terms.add(normalized_term)
        seen_definitions.add(normalized_definition)
        definitions.append(
            {"term": term, "definition": definition, "source_sentence": sentence}
        )
    return definitions


def generate_grounded_questions(
    text: str,
    count: int,
    difficulty: str,
    *,
    progress_callback: Callable[[int, str], None] | None = None,
) -> list[dict]:
    if count not in (10, 20, 30, 50):
        raise ValueError("Question count must be 10, 20, 30, or 50.")
    if difficulty not in ("Easy", "Medium", "Hard"):
        raise ValueError("Choose Easy, Medium, or Hard difficulty.")
    if progress_callback:
        progress_callback(15, "Finding explicit definitions in the notes")
    definitions = _extract_definitions(text)
    if progress_callback:
        progress_callback(35, f"Found {len(definitions)} distinct factual definitions")
    if len(definitions) < count or len(definitions) < 4:
        raise InsufficientSourceContentError(len(definitions), count)

    questions = []
    for index, fact in enumerate(definitions[:count]):
        distractors = [
            item["definition"]
            for other_index, item in enumerate(definitions)
            if other_index != index
        ]
        rng = random.Random(fact["term"].casefold())
        rng.shuffle(distractors)
        options = [fact["definition"], *distractors[:3]]
        rng.shuffle(options)
        if len({option.casefold() for option in options}) != 4:
            continue
        correct_option = "ABCD"[options.index(fact["definition"])]
        questions.append(
            {
                "question_text": (
                    f'According to the notes, what best describes {fact["term"]}?'
                ),
                "options": options,
                "correct_option": correct_option,
                "explanation": f'The notes state: "{fact["source_sentence"]}"',
                "difficulty": difficulty,
                "topic_name": "",
                "source_sentence": fact["source_sentence"],
            }
        )
        if progress_callback:
            progress_callback(
                35 + int(60 * len(questions) / count),
                f"Building question {len(questions)} of {count}",
            )

    if len(questions) != count:
        raise InsufficientSourceContentError(len(questions), count)
    if progress_callback:
        progress_callback(100, "Validated every question against its source sentence")
    return questions
