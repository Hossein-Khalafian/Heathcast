from scan import inspect_html


PAGE = """
<h1>Tickets</h1>
<h3>Prices</h3>
<img src="poster.jpg">
<img src="logo.jpg" alt="City logo">
<button></button>
<button>Buy</button>
<input placeholder="Email">
<label for="qty">Count</label>
<input id="qty">
"""


def test_real_barriers_on_a_page():
    found = inspect_html(PAGE)
    assert found["pictures"] == ["poster.jpg"]
    assert found["buttons"] == ["button"]
    assert found["fields"] == ["input"]
    assert "skipped a level" in found["headings"]
    assert any("poster.jpg" in line for line in found["fixes"])
    assert found["help"]["pictures"]
    assert any("City logo" in line for line in found["help"]["described"])