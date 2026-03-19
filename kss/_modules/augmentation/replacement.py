# Copyright (C) 2021 Hyunwoong Ko <kevin.brain@kakaobrain.com> and Sang Park <sang.park@dnotitia.com>
# All rights reserved.

# This was copied from KoEDA [https://github.com/toriving/KoEDA]
# And modified by Hyunwoong Ko [https://github.com/hyunwoongko]

import random
from itertools import repeat, chain
from typing import Union, List

from kss._modules.morphemes.split_morphemes import split_morphemes
from kss._modules.augmentation.utils import get_synonyms
from kss._modules.augmentation.distance import hangul_levenshtein


class SynonymReplacement:

    def __init__(self, backend):
        """Initialize the SynonymReplacement with a backend for morpheme analysis."""
        self.backend = backend

    def __call__(self, *args, **kwargs):
        """Make the class callable, delegates to synonym_replacement."""
        return self.synonym_replacement(*args, **kwargs)

    def synonym_replacement(self, data: Union[List[str], str], p: float=0.1,
        repetition: int=1, verbose: bool=False) -> Union[List[str], str]:
        """Perform synonym replacement on the input data.
        
        Args:
            data: Input text (str) or list of texts (List[str])
            p: Probability of replacing each word with its synonym
            repetition: Number of times to apply the augmentation
            verbose: Whether to print verbose output
            
        Returns:
            Augmented text(s) with synonyms replaced
        """
        if isinstance(data, list):
            result = []
            for _ in range(repetition):
                result.extend([self._replacement(text, p, verbose) for text in data])
            return result
        else:
            if repetition == 1:
                return self._replacement(data, p, verbose)
            else:
                return [self._replacement(data, p, verbose) for _ in range(repetition)]

    def _replacement(self, data: str, p: float=0.1, verbose: bool=False) -> str:
        """Replace words in a single string with their synonyms.
        
        Args:
            data: Input text string
            p: Probability of replacing each word
            verbose: Whether to print verbose output
            
        Returns:
            Text with some words replaced by synonyms
        """
        # Split the text into morphemes using the backend
        morphemes = split_morphemes(data, backend=self.backend)
        
        result = []
        for morpheme in morphemes:
            # Get the text from the morpheme (could be object with .text or tuple)
            if hasattr(morpheme, 'text'):
                text = morpheme.text
            elif isinstance(morpheme, tuple):
                text = morpheme[0]
            else:
                text = morpheme
            
            # Decide whether to replace this word with a synonym
            if random.random() < p:
                synonyms = get_synonyms(text)
                if synonyms:
                    result.append(random.choice(synonyms))
                else:
                    result.append(text)
            else:
                result.append(text)
        
        return ''.join(result)
