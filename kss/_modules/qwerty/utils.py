# Copyright (C) 2021 Hyunwoong Ko <kevin.brain@kakaobrain.com> and Sang Park <sang.park@dnotitia.com>
# All rights reserved.

import math
import re

ENGLISH = "rRseEfaqQtTdwWczxvgASDFGZXCVkoiOjpuPhynbmlYUIHJKLBNM"
HANGUL = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎㅁㄴㅇㄹㅎㅋㅌㅊㅍㅏㅐㅑㅒㅓㅔㅕㅖㅗㅛㅜㅠㅡㅣㅛㅕㅑㅗㅓㅏㅣㅠㅜㅡ"
LEADS = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
TAILS = "ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"

HANGUL_FIRST = 44032
HANGUL_LAST = 55203
VOWELS_FIRST = 28
CONSONANT_FIRST = 12593
VOWEL_LAST = 12643

ENGLISH_INDEX = (lambda en: {en[i]: i for i in range(len(en))})(ENGLISH)
HANGUL_INDEX = (lambda kr: {i: w for i, w in enumerate(kr)})(HANGUL)

CONNECTABLE_CONSONANTS = {
    'ㄱㅅ': 'ㄳ',
    'ㄴㅈ': 'ㄵ',
    'ㄴㅎ': 'ㄶ',
    'ㄹㄱ': 'ㄺ',
    'ㄹㅁ': 'ㄻ',
    'ㄹㅂ': 'ㄼ',
    'ㄹㅅ': 'ㄽ',
    'ㄹㅌ': 'ㄾ',
    'ㄹㅍ': 'ㄿ',
    'ㄹㅎ': 'ㅀ',
    'ㅂㅅ': 'ㅄ'
}

CONNECTABLE_VOWELS = {
    'ㅗㅏ': 'ㅘ',
    'ㅗㅐ': 'ㅙ',
    'ㅗㅣ': 'ㅚ',
    'ㅜㅓ': 'ㅝ',
    'ㅜㅔ': 'ㅞ',
    'ㅜㅣ': 'ㅟ',
    'ㅡㅣ': 'ㅢ'
}


def is_vowel(e):
    return [k for k, v in HANGUL_INDEX.items() if v == e][0] >= VOWELS_FIRST


def is_hangul(char):
    if len(char) > 1:
        raise Exception("`char` must be a single character.")
    return re.match("[ㄱ-ㅎㅏ-ㅣ가-힣]", char) is not None


def index_of(val, _list):
    try:
        return _list.index(val)
    except ValueError:
        return -1


def generate_hangul(*args):
    """TODO: Implement this function"""
    # Handle input
    if len(args) == 0:
        return ""
    
    if len(args) == 1:
        if isinstance(args[0], list):
            lead, vowel_1, vowel_2, tail_1, tail_2 = args[0]
        else:
            return args[0]
    else:
        lead = args[0] if len(args) > 0 else -1
        vowel_1 = args[1] if len(args) > 1 else -1
        vowel_2 = args[2] if len(args) > 2 else -1
        tail_1 = args[3] if len(args) > 3 else -1
        tail_2 = args[4] if len(args) > 4 else -1
    
    # Handle vowel
    if vowel_2 != -1:
        v1 = HANGUL[vowel_1]
        v2 = HANGUL[vowel_2]
        key = v1 + v2
        if key in CONNECTABLE_VOWELS:
            vowel_index = index_of(CONNECTABLE_VOWELS[key], VOWELS)
        else:
            vowel_index = vowel_1
    else:
        vowel_index = vowel_1
    
    # Handle tail
    if tail_2 != -1:
        t1 = HANGUL[tail_1]
        t2 = HANGUL[tail_2]
        key = t1 + t2
        if key in CONNECTABLE_CONSONANTS:
            tail_index = index_of(CONNECTABLE_CONSONANTS[key], TAILS)
        else:
            tail_index = tail_1
    else:
        tail_index = tail_1
    
    # Return vowel only if lead is -1
    if lead == -1:
        return HANGUL[vowel_index]
    
    # Generate hangul
    code = HANGUL_FIRST + lead * 588 + vowel_index * 28 + tail_index + 1
    return chr(code)


def separate_hangul(hangul_text):
    code = ord(hangul_text)

    return [-1, -1, -1, -1, -1]
