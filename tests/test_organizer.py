"""Unit tests for classification, learning from corrections, and moving files."""
import json
import os

import pytest

from ai.keyword_engine import MAX_BOOST, KeywordEngine
from config.file_types import get_file_category
from core.learning_memory import LearningMemory
from core.organizer import FileOrganizer


@pytest.fixture
def memory_path(tmp_path):
    return str(tmp_path / "learning_memory.json")


# ---------- keyword classifier ----------

def test_resume_text_is_classified_as_resume(memory_path):
    engine = KeywordEngine(learning_memory_path=memory_path)
    category, confidence, scores = engine.classify(
        "My resume: education, skills, internship experience and projects. LinkedIn profile attached."
    )
    assert category == "Resume"
    assert 0.0 < confidence <= 1.0
    assert scores["Resume"] > scores["Finance"]


def test_invoice_text_is_classified_as_finance(memory_path):
    engine = KeywordEngine(learning_memory_path=memory_path)
    category, _, _ = engine.classify("Invoice #42: payment amount due, tax included, bank transaction receipt")
    assert category == "Finance"


def test_text_with_no_keywords_has_zero_confidence(memory_path):
    engine = KeywordEngine(learning_memory_path=memory_path)
    _, confidence, scores = engine.classify("zzz qqq")
    assert confidence == 0.0
    assert all(s == 0 for s in scores.values())


# ---------- learning from corrections ----------

def test_correction_is_saved_and_reloaded(memory_path):
    mem = LearningMemory(filepath=memory_path)
    boosted = mem.record_correction("budget notes for the quarter", "Projects")
    assert "budget" in boosted
    with open(memory_path, encoding="utf-8") as f:
        saved = json.load(f)
    assert saved["keyword_boosts"]["budget"]["Projects"] == 1
    assert LearningMemory(filepath=memory_path).get_boosts()["budget"]["Projects"] == 1


def test_correction_with_no_known_keywords_writes_nothing(memory_path):
    mem = LearningMemory(filepath=memory_path)
    assert mem.record_correction("zzz qqq", "Study") == []
    assert not os.path.exists(memory_path)


def test_learned_boost_changes_the_classification(memory_path):
    text = "budget"   # a Finance keyword
    engine = KeywordEngine(learning_memory_path=memory_path)
    assert engine.classify(text)[0] == "Finance"
    mem = LearningMemory(filepath=memory_path)
    for _ in range(3):
        mem.record_correction(text, "Projects")
    engine.reload_memory()
    assert engine.classify(text)[0] == "Projects"


def test_boost_is_capped(memory_path):
    mem = LearningMemory(filepath=memory_path)
    for _ in range(MAX_BOOST + 10):
        mem.record_correction("budget", "Projects")
    engine = KeywordEngine(learning_memory_path=memory_path)
    _, _, scores = engine.classify("budget")
    assert scores["Projects"] == MAX_BOOST


def test_corrupt_memory_file_is_ignored(memory_path):
    with open(memory_path, "w", encoding="utf-8") as f:
        f.write("{not json")
    assert LearningMemory(filepath=memory_path).get_boosts() == {}


# ---------- file types ----------

@pytest.mark.parametrize("name,expected", [
    ("report.PDF", "Documents"), ("photo.jpeg", "Images"), ("clip.mkv", "Videos"),
    ("song.wav", "Audio"), ("backup.zip", "Archives"), ("script.py", "Others"), ("noext", "Others"),
])
def test_file_category_by_extension(name, expected):
    assert get_file_category(name) == expected


# ---------- organizer ----------

def test_organizer_moves_file_and_avoids_overwriting(tmp_path):
    base = tmp_path / "sorted"
    org = FileOrganizer(str(base))
    first = tmp_path / "cv.txt"
    first.write_text("one")
    dest1 = org.organize(str(first), "Resume")
    assert dest1 == str(base / "Resume" / "cv.txt")
    second = tmp_path / "cv.txt"
    second.write_text("two")
    dest2 = org.organize(str(second), "Resume")
    assert dest2 == str(base / "Resume" / "cv_1.txt")
    assert (base / "Resume" / "cv.txt").read_text() == "one"
    assert (base / "Resume" / "cv_1.txt").read_text() == "two"


def test_organizer_unknown_category_goes_to_others_and_same_folder_is_a_no_op(tmp_path):
    org = FileOrganizer(str(tmp_path))
    f = tmp_path / "x.bin"
    f.write_text("data")
    dest = org.organize(str(f), "NotACategory")
    assert dest == str(tmp_path / "Others" / "x.bin")
    assert org.organize(dest, "Others") == dest


# ---------- metadata ----------

def test_metadata_counts_words_and_ranks_tags(tmp_path):
    pytest.importorskip("langdetect")
    from ai.metadata_extractor import extract_metadata
    f = tmp_path / "notes.txt"
    text = "exam exam exam lecture notes for the course syllabus and the exam"
    f.write_text(text)
    meta = extract_metadata(text, str(f), "Study")
    assert meta["word_count"] == len(text.split())
    assert meta["tags"][0] == "exam"
    assert len(meta["tags"]) <= 8
