"""Tests for the HTML-to-text cleaning used by the page-reader tool."""

from tools.visit import clean_html


def test_strips_scripts_and_styles():
    html = """
    <html><head><style>.x{color:red}</style></head>
    <body>
      <nav>menu home about</nav>
      <p>Hello world</p>
      <script>alert('nope')</script>
      <footer>copyright</footer>
    </body></html>
    """
    text = clean_html(html)
    assert "Hello world" in text
    assert "alert" not in text        # script removed
    assert "color:red" not in text    # style removed
    assert "menu home about" not in text  # nav removed
    assert "copyright" not in text    # footer removed


def test_drops_blank_lines():
    # Blank/whitespace-only lines in the source are removed.
    text = clean_html("<p>one</p>\n\n   \n<p>two</p>")
    assert text.splitlines() == ["one", "two"]


def test_truncates_long_content():
    html = "<p>" + ("A" * 100) + "</p>"
    text = clean_html(html, max_chars=20)
    assert text.endswith("[TRUNCATED]")
    assert len(text) < 100
