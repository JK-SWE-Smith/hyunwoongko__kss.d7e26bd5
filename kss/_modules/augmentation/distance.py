# Copyright (C) 2021 Hyunwoong Ko <kevin.brain@kakaobrain.com> and Sang Park <sang.park@dnotitia.com>
# All rights reserved.

import jamo
import numpy as np

hangul_distance_map = {}
hangul_distance_map.update({lead: 0.5 for lead in jamo.JAMO_LEADS})
hangul_distance_map.update({vowel: 0.5 for vowel in jamo.JAMO_VOWELS})
hangul_distance_map.update({tail: 0.25 for tail in jamo.JAMO_TAILS})


def hangul_levenshtein(a, b, normalize=False, decompose=True, lowercase=False, verbose=False, insertions_cost_ratio=0.6, deletions_cost_ratio=0.4):
    """
    In most, Korean people can identify a word even if only the lead consonants of the word are given.
    For example, 'ㄱ' and 'ㅅ' can be identified as '감사' and 'ㅎ' and 'ㅇ' can be identified as '하이'.
    But, if only tail consonants of the word are given, it is very hard to identify the word.
    For example, We can't identify it's '감사' if ['ㅁ', None] is given.

    Let's say we have a source word and two candidate words like the following:

    - source_word = "또또칸"
    - candidate_1 = "똑똑한"
    - candidate_2 = "고소한"

    With original Levenshtein distance, the distance between `source_word` and `candidate_1` is 3
    and the distance between `source_word` and `candidate_2` is also 3. But, with Hangul Levenshtein
    distance, the distance between `source_word` and `candidate_1` can be decreased to 0.7, but the
    distance between `source_word` and `candidate_2` is 1.5. And we all know that '똑똑한' is much
    closer to '또또칸' than '고소한'.
    """
    # Preprocess: lowercase if needed
    if lowercase:
        a = a.lower()
        b = b.lower()
    
    # Decompose Hangul characters into jamo if needed
    if decompose:
        a = jamo.hangul_to_jamo(a)
        b = jamo.hangul_to_jamo(b)
    
    # Get the jamo sequences
    a_jamos = list(a)
    b_jamos = list(b)
    
    if verbose:
        print(f"a_jamos: {a_jamos}")
        print(f"b_jamos: {b_jamos}")
    
    # Initialize the DP table
    m, n = len(a_jamos), len(b_jamos)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    # Base cases: insertions and deletions
    for i in range(m + 1):
        if i > 0:
            cost_a = hangul_distance_map.get(a_jamos[i-1], 1.0)
            dp[i][0] = dp[i-1][0] + deletions_cost_ratio * cost_a
        else:
            dp[i][0] = 0
    
    for j in range(n + 1):
        if j > 0:
            cost_b = hangul_distance_map.get(b_jamos[j-1], 1.0)
            dp[0][j] = dp[0][j-1] + insertions_cost_ratio * cost_b
        else:
            dp[0][j] = 0
    
    # Fill the DP table
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            a_char = a_jamos[i-1]
            b_char = b_jamos[j-1]
            
            if a_char == b_char:
                # Same character: no cost
                dp[i][j] = dp[i-1][j-1]
            else:
                # Different characters: calculate cost based on hangul_distance_map
                cost_a = hangul_distance_map.get(a_char, 1.0)
                cost_b = hangul_distance_map.get(b_char, 1.0)
                
                # Calculate costs for each operation
                # Substitution: use the cost of the source character
                substitution_cost = dp[i-1][j-1] + cost_a
                
                # Deletion: cost of deleting character a
                deletion_cost = dp[i-1][j] + deletions_cost_ratio * cost_a
                
                # Insertion: cost of inserting character b
                insertion_cost = dp[i][j-1] + insertions_cost_ratio * cost_b
                
                # Take the minimum
                dp[i][j] = min(substitution_cost, deletion_cost, insertion_cost)
                
                if verbose:
                    print(f"i={i}, j={j}: a={a_char}, b={b_char}")
                    print(f"  substitution: {dp[i-1][j-1]} + {cost_a} = {substitution_cost}")
                    print(f"  deletion: {dp[i-1][j]} + {deletions_cost_ratio} * {cost_a} = {deletion_cost}")
                    print(f"  insertion: {dp[i][j-1]} + {insertions_cost_ratio} * {cost_b} = {insertion_cost}")
                    print(f"  result: {dp[i][j]}")
    
    # Return normalized or raw distance
    if normalize:
        max_len = max(m, n)
        if max_len == 0:
            return 0.0
        return dp[m][n] / max_len
    
    return dp[m][n]
