import html.parser
import pathlib
import unittest
from urllib.parse import unquote, urlsplit


ARCHIVE = pathlib.Path(__file__).resolve().parents[1] / "stanford"
ORIGINAL = "Stanford_University_PhD_Thesis_QingyunSun.pdf"
READING_COPY = "optimization-based-modeling-sun.pdf"
THESIS_PAGE = "dissertation.html"


class Page(html.parser.HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.meta = {}
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "a" and values.get("href"):
            self.links.append(values["href"])
        if tag == "meta" and values.get("name"):
            self.meta[values["name"]] = values["content"]


class StanfordArchiveTests(unittest.TestCase):
    def test_archive_links_to_thesis_and_original(self):
        links = Page(ARCHIVE / "index.html").links
        self.assertIn(THESIS_PAGE, links)
        self.assertIn(ORIGINAL, links)
        urls = [urlsplit(link) for link in links]
        local_pdfs = {unquote(url.path) for url in urls if not url.scheme and url.path.endswith(".pdf")}
        self.assertGreaterEqual(len(local_pdfs), 16)
        self.assertEqual(
            local_pdfs | {READING_COPY},
            {pdf.name for pdf in ARCHIVE.glob("*.pdf")},
        )
        for filename in local_pdfs:
            with self.subTest(filename=filename), (ARCHIVE / filename).open("rb") as pdf:
                self.assertEqual(pdf.read(5), b"%PDF-")

    def test_thesis_metadata_matches_both_public_downloads(self):
        page = Page(ARCHIVE / THESIS_PAGE)
        self.assertIn(ORIGINAL, page.links)
        self.assertIn(READING_COPY, page.links)
        self.assertEqual(page.meta["citation_pdf_url"], f"https://billsun.ai/stanford/{READING_COPY}")
        self.assertEqual(page.meta["citation_title"], "Optimization-based Modeling in Investment and Data Science")
        self.assertEqual(page.meta["citation_author"], "Sun, Qingyun")
        self.assertEqual(page.meta["citation_publication_date"], "2020")
        self.assertLess((ARCHIVE / READING_COPY).stat().st_size, 5_000_000)
        with (ARCHIVE / READING_COPY).open("rb") as pdf:
            self.assertEqual(pdf.read(5), b"%PDF-")
