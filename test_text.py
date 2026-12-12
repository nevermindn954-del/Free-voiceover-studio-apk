import pytest
from vostudio.text import split_scenes, wer
from vostudio.config import Config, load_config, save_config


def words(s):
    return len(s.split())


def test_split_respects_bounds():
    script = " ".join(f"This is sentence number {i} with some extra words to pad it out." for i in range(30))
    scenes = split_scenes(script)
    assert all(15 <= words(s) <= 25 for s in scenes[:-1])
    assert words(scenes[-1]) <= 25


def test_split_no_punctuation_blob():
    blob = " ".join(f"w{i}" for i in range(400))
    scenes = split_scenes(blob)
    assert all(words(s) <= 25 for s in scenes)
    assert all(words(s) >= 15 for s in scenes[:-1])
    assert " ".join(scenes).split() == blob.split()


@pytest.mark.parametrize("bad", ["", "   \n\t "])
def test_split_empty_raises_valueerror(bad):
    with pytest.raises(ValueError):
        split_scenes(bad)


def test_split_bengali_preserved():
    text = "আমি বাংলায় গান গাই। " * 12 + "আমার সোনার বাংলা আমি তোমায় ভালোবাসি।"
    scenes = split_scenes(text)
    assert " ".join(scenes).split() == text.split()


def test_wer_identical_is_zero():
    assert wer("hello brave new world", "hello brave new world") == 0.0


def test_wer_one_substitution_in_four_words_is_0_25():
    assert wer("hello brave new world", "hello brave old world") == 0.25


def test_config_roundtrip_defaults_cloud_off(tmp_path):
    p = tmp_path / "c.json"
    cfg = Config(data_dir=tmp_path)
    assert cfg.cloud_enabled is False
    save_config(cfg, p)
    back = load_config(p)
    assert back.cloud_enabled is False and back.engine == "local" and back.data_dir == tmp_path
