# Copyright (C) 2021 Hyunwoong Ko <kevin.brain@kakaobrain.com> and Sang Park <sang.park@dnotitia.com>
# All rights reserved.

# This code was copied from korean-romanizer [https://github.com/osori/korean-romanizer]
# And modified by Hyunwoong Ko [https://github.com/hyunwoongko] and Sohyeon Yim [https://github.com/sohyunwriter]

import re
from functools import partial
from typing import Union, List, Tuple

from unidecode import unidecode

from kss._modules.g2p.g2p import g2p
from kss._modules.romanization.utils import pronounce, Syllable
from kss._utils.multiprocessing import _run_job
from kss._utils.sanity_checks import _check_text, _check_type, _check_num_workers, _check_analyzer_backend_mecab_pecab_only

vowel = {
    # 단모음 monophthongs
    'ㅏ': 'a',
    'ㅓ': 'eo',
    'ㅗ': 'o',
    'ㅜ': 'u',
    'ㅡ': 'eu',
    'ㅣ': 'i',
    'ㅐ': 'ae',
    'ㅔ': 'e',
    'ㅚ': 'oe',
    'ㅟ': 'wi',
    # 이중모음 diphthongs
    'ㅑ': 'ya',
    'ㅕ': 'yeo',
    'ㅛ': 'yo',
    'ㅠ': 'yu',
    'ㅒ': 'yae',
    'ㅖ': 'ye',
    'ㅘ': 'wa',
    'ㅙ': 'wae',
    'ㅝ': 'wo',
    'ㅞ': 'we',
    'ㅢ': 'ui',  # [붙임 1] ‘ㅢ’는 ‘ㅣ’로 소리 나더라도 ‘ui’로 적는다.
}

# 초성 Choseong (Syllable Onset)
onset = {
    # 파열음 stops/plosives
    'ᄀ': 'g',
    'ᄁ': 'kk',
    'ᄏ': 'k',
    'ᄃ': 'd',
    'ᄄ': 'tt',
    'ᄐ': 't',
    'ᄇ': 'b',
    'ᄈ': 'pp',
    'ᄑ': 'p',
    # 파찰음 affricates
    'ᄌ': 'j',
    'ᄍ': 'jj',
    'ᄎ': 'ch',
    # 마찰음 fricatives
    'ᄉ': 's',
    'ᄊ': 'ss',
    'ᄒ': 'h',
    # 비음 nasals
    'ᄂ': 'n',
    'ᄆ': 'm',
    # 유음 liquids
    'ᄅ': 'r',
    # Null sound
    'ᄋ': '',
}

coda = {
    # 파열음 stops/plosives
    'ᆨ': 'k',
    'ᆮ': 't',
    'ᆸ': 'p',
    # 비음 nasals
    'ᆫ': 'n',
    'ᆼ': 'ng',
    'ᆷ': 'm',
    # 유음 liquids
    'ᆯ': 'l',
    None: '',
}


def romanize(
    text: Union[str, List[str], Tuple[str]],
    use_morpheme_info: bool = True,
    backend: str = "auto",
    convert_english_to_hangul_phonemes: bool = False,
    convert_numbers_to_hangul_phonemes: bool = False,
    num_workers: Union[int, str] = "auto",
) -> Union[str, List[str]]:
    """
    This romanizes Korean text.

    Args:
        text (Union[str, List[str], Tuple[str]]): single text or list of texts
        use_morpheme_info (bool): whether to use morpheme information or not
        backend (str): morpheme analyzer backend. 'mecab', 'pecab' are supported
        convert_english_to_hangul_phonemes (bool): whether to convert English to Hangul phonemes or not
        convert_numbers_to_hangul_phonemes (bool): whether to convert numbers to Hangul phonemes or not
        num_workers (Union[int, str]): the number of multiprocessing workers

    Returns:
        Union[str, List[str]]: romanized text or list of romanized texts

    Examples:
        >>> from kss import Kss
        >>> romanize = Kss("romanize")
        >>> text = "안녕하세요"
        >>> romanize(text)
        'annyeonghaseyo'
        >>> text = "대관령"
        >>> romanize(text)
        'daegwallyeong'

    References:
        This was copied from [korean-romanizer](https://github.com/osori/korean-romanizer) and modified by Kss
    """

    text, finish = _check_text(text)

    if finish:
        return text

    use_morpheme_info = _check_type(use_morpheme_info, "use_morpheme_info", bool)
    _check_analyzer_backend_mecab_pecab_only(backend)
    convert_english_to_hangul_phonemes = _check_type(convert_english_to_hangul_phonemes,
                                                     "convert_english_to_hangul_phonemes", bool)
    convert_numbers_to_hangul_phonemes = _check_type(convert_numbers_to_hangul_phonemes,
                                                     "convert_numbers_to_hangul_phonemes", bool)
    num_workers = _check_num_workers(text, num_workers)

    return _run_job(
        func=partial(
            _romanize,
            use_morpheme_info=use_morpheme_info,
            backend=backend,
            convert_english_to_hangul_phonemes=convert_english_to_hangul_phonemes,
            convert_numbers_to_hangul_phonemes=convert_numbers_to_hangul_phonemes,
        ),
        inputs=text,
        num_workers=num_workers,
    )


def _romanize(text, use_morpheme_info=True, backend='auto',
    convert_english_to_hangul_phonemes=False,
    convert_numbers_to_hangul_phonemes=False):
    """TODO: Implement this function"""
    # Convert English to Hangul phonemes if requested
    if convert_english_to_hangul_phonemes:
        text = unidecode(text)

    # Convert numbers to Hangul phonemes if requested
    if convert_numbers_to_hangul_phonemes:
        hangul_numbers = {
            '0': '영', '1': '일', '2': '이', '3': '삼', '4': '사',
            '5': '오', '6': '육', '7': '칠', '8': '팔', '9': '구'
        }
        for num, hangul in hangul_numbers.items():
            text = text.replace(num, hangul)

    # Get phoneme information using g2p
    phonemes = g2p(text, use_morpheme_info=use_morpheme_info, backend=backend)

    # Romanize each phoneme
    result = []
    for phoneme in phonemes:
        # Get the pronounced form of the syllable
        pronounced = pronounce(phoneme)

        # Convert each component to romanized form
        onset_char = pronounced.onset
        vowel_char = pronounced.vowel
        coda_char = pronounced.coda

        # Get romanized onset, vowel, and coda
        onset_romanized = onset.get(onset_char, '')
        vowel_romanized = vowel.get(vowel_char, '')
        coda_romanized = coda.get(coda_char, '')

        # Combine them
        result.append(onset_romanized + vowel_romanized + cda_romanized)

    return ''.join(result)
