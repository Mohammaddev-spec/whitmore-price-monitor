from src.monitor import detect_changes


def test_detect_changes():
    previous = {"https://example.com/a": 20.0}
    current = [{"url": "https://example.com/a", "name": "Item A", "price": 18.0}]

    changes = detect_changes(previous, current)

    assert len(changes) == 1
    assert changes[0].amount == -2.0
    assert round(changes[0].percent, 2) == -10.0
