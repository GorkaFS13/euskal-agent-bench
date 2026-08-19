from src.evaluate import score


def test_exact_with_per_language_expected():
    task = {"expected": {"type": "exact",
                         "value": {"en": "Thursday", "es": "jueves", "eu": "osteguna"}}}
    assert score(task, "Osteguna", "eu")
    assert score(task, "thursday", "en")
    assert not score(task, "Thursday", "eu")  # answering in English to a Basque task


def test_numeric_accepts_both_decimal_conventions():
    task = {"expected": {"type": "numeric", "value": 1500.40}}
    assert score(task, "1,500.40 EUR", "en")
    assert score(task, "1.500,40 €", "es")
    assert score(task, "1500,4", "eu")
    assert not score(task, "1500,39", "es")


def test_numeric_thousands_only():
    task = {"expected": {"type": "numeric", "value": 552593479791}}
    assert score(task, "552.593.479.791", "es")
    assert score(task, "552,593,479,791", "en")


def test_exact_cs_is_case_sensitive():
    task = {"expected": {"type": "exact_cs", "value": "KAIXO MUNDUA"}}
    assert score(task, "KAIXO MUNDUA", "eu")
    assert not score(task, "kaixo mundua", "eu")


def test_none_answer_fails():
    task = {"expected": {"type": "exact", "value": "x"}}
    assert not score(task, None, "en")
