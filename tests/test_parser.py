from src.parser import clean_text, parse_price, parse_product_page, parse_shop_page


def test_clean_text():
    assert clean_text("  Hello\n  world  ") == "Hello world"


def test_parse_price():
    assert parse_price("£20.25 Price") == 20.25
    assert parse_price("The Endless Summer 1966") is None


def test_parse_shop_page():
    html = """
    <a href="/product-page/test-shirt">
        Test Shirt
        <span>£20.25</span>
    </a>
    <a href="/product-page/test-shirt">Test Shirt</a>
    """

    result = parse_shop_page(html, "https://example.com")

    assert len(result) == 1
    assert result[0]["name"] == "Test Shirt"
    assert result[0]["price"] == 20.25
    assert result[0]["url"] == "https://example.com/product-page/test-shirt"


def test_product_page():
    html = """
    <html>
      <head>
        <meta property="og:title" content="Test Shirt">
        <meta property="og:image" content="https://example.com/a.jpg">
        <meta property="og:description" content="A test product.">
      </head>
      <body>
        <h1>Test Shirt</h1>
        <div>£20.25 Price</div>
        <div>Style*</div>
        <div>Color*</div>
        <div>Size*</div>
      </body>
    </html>
    """

    result = parse_product_page(html, "https://example.com/product-page/test")

    assert result["name"] == "Test Shirt"
    assert result["price"] == 20.25
    assert result["image_url"] == "https://example.com/a.jpg"
    assert result["options"] == "Style, Color, Size"
