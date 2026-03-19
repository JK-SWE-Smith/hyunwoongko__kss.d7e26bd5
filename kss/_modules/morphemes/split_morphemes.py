# Copyright (C) 2021 Hyunwoong Ko <kevin.brain@kakaobrain.com> and Sang Park <sang.park@dnotitia.com>
# All rights reserved.

from functools import partial
from typing import List, Union, Tuple

from kss._utils.multiprocessing import _run_job
from kss._utils.sanity_checks import (
    _check_text,
    _check_analyzer_backend_mecab_pecab_only,
    _check_num_workers,
    _check_type,
)


def split_morphemes(text: Union[str, List[str], Tuple[str]], backend: str=
    'auto', num_workers: Union[int, str]='auto', drop_space: bool=True
    ) ->Union[List[Tuple[str, str]], List[List[Tuple[str, str]]], Union[
    List, Tuple]]:
    """
    This splits texts into morphemes.

    Args:
        text (Union[str, List[str], Tuple[str]]): single text or list/tuple of texts
        backend (str): morpheme analyzer backend. 'mecab', 'pecab' are supported.
        num_workers (Union[int, str])): the number of multiprocessing workers
        drop_space (bool): drop all spaces in output or not

    Returns:
        Union[List[Tuple[str, str]], List[List[Tuple[str, str]]], Union[List, Tuple]]:
            outputs of morpheme analysis.

    Examples:
        >>> from kss import Kss
        >>> split_morphemes = Kss("split_morphemes")
        >>> text = "아버지가방에들어오시다."
        >>> output = split_morphemes(text)
        >>> print(output)
        [('아버지', 'NNG'), ('가', 'JKS'), ('방', 'NNG'), ('에', 'JKB'), ('들어오', 'VV'), ('시', 'EP'), ('다', 'EF'), ('.', 'SF')]
    """
    # Check and validate inputs
    text = _check_text(text)
    backend = _check_analyzer_backend_mecab_pecab_only(backend)
    num_workers = _check_num_workers(num_workers)
    _check_type(text, (str, list, tuple), 'text')

    # Import the backend analyzer
    from kss._utils.analyzer import _get_analyzer

    # Get the analyzer
    analyzer = _get_analyzer(backend)

    # Define the processing function
    def process(text):
        result = analyzer.analyze(text)
        if drop_space:
            result = [(morpheme, tag) for morpheme, tag in result if morpheme.strip() != '']
        return result

    # Run the job with multiprocessing
    return _run_job(process, text, num_workers)
