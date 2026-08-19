from src.locales import AGENT_SYSTEM, ANSWER_KEYWORDS, LANGS, PROMPTING_SYSTEM, extract_answer


def test_extract_answer_per_language():
    assert extract_answer("blah\nANSWER: 42", "en") == "42"
    assert extract_answer("bla\nRESPUESTA: 42", "es") == "42"
    assert extract_answer("tira\nERANTZUNA: 42", "eu") == "42"


def test_wrong_language_keyword_is_a_contract_violation():
    # answering with the English keyword to a Basque-contract task must not count
    assert extract_answer("ANSWER: 42", "eu") is None


def test_last_answer_line_wins():
    assert extract_answer("ERANTZUNA: 1\nzuzenketa:\nERANTZUNA: 2", "eu") == "2"


def test_every_system_prompt_states_its_own_keyword():
    for lang in LANGS:
        keyword = ANSWER_KEYWORDS[lang]
        assert f"{keyword}:" in PROMPTING_SYSTEM[lang]
        assert f"{keyword}:" in AGENT_SYSTEM[lang]
        # and no other locale's keyword leaks into the prompt
        for other, other_keyword in ANSWER_KEYWORDS.items():
            if other != lang:
                assert f"{other_keyword}:" not in PROMPTING_SYSTEM[lang]
