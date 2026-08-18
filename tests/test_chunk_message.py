from bot import chunk_message

# testing the ability to chunk messages as discord has a limit of 2000 characters

def test_short_string_returns_single_chunk():
    result = chunk_message("hello world")
    assert result == ["hello world"]

def test_long_string_splits_at_word_boundary():
    text = "a" * 1990 + " " + "b" * 20   # almost at the boundary
    result = chunk_message(text)
    assert len(result) == 2

def test_string_with_no_spaces_hard_cuts():
    text = "a" * 2500   # no spaces anywhere
    result = chunk_message(text)
    assert len(result) == 2
    assert len(result[0]) == 2000   # boundary case