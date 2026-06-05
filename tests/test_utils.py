import pytest
from pathlib import Path

def test_parse_csv():
    from src.face_search_app import _parse_csv
    assert _parse_csv("google, bing, pixabay") == ["google", "bing", "pixabay"]
    assert _parse_csv("GOOGLE") == ["google"]
    assert _parse_csv("") == []
    assert _parse_csv(None) == []
    assert _parse_csv("  a  ,  b  ") == ["a", "b"]

def test_hash_text():
    from src.face_search_app import _hash_text
    assert _hash_text("test") == "098f6bcd4621d373cade4e832627b4f6"
    assert _hash_text("") == "d41d8cd98f00b204e9800998ecf8427e"

def test_safe_ext_from_url():
    from src.face_search_app import _safe_ext_from_url
    assert _safe_ext_from_url("http://example.com/image.png") == ".png"
    assert _safe_ext_from_url("http://example.com/image.JPG") == ".jpg"
    assert _safe_ext_from_url("http://example.com/file.txt") == ".jpg" # Fallback
    assert _safe_ext_from_url("http://example.com/no-ext") == ".jpg" # Fallback

def test_compute_md5(tmp_path):
    from src.face_search_app import _compute_md5
    # Create a temporary file
    test_file = tmp_path / "test.txt"
    test_file.write_text("hello world")
    
    # Check MD5 of "hello world"
    expected_md5 = "5eb63bbbe01eeed093cb22bb8f5acdc3"
    assert _compute_md5(test_file) == expected_md5
