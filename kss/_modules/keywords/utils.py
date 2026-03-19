# Copyright (C) 2021 Hyunwoong Ko <kevin.brain@kakaobrain.com> and Sang Park <sang.park@dnotitia.com>
# All rights reserved.

# This code was copied from KR-WordRank [https://github.com/lovit/KR-WordRank]
# And modified by Hyunwoong Ko [https://github.com/hyuwoongko]

# Almost all code for wordrank is same with the original code.
# But there are unnecessary dependencies (scikit-learn, numpy, scipy).
# So I removed such dependencies for this project.

from collections import defaultdict

from kss._modules.morphemes.split_morphemes import split_morphemes


def hits(graph, beta, max_iter=50, bias=None, verbose=True,
         sum_weight=100, number_of_nodes=None, converge=0.001):
    """
    It trains rank of node using HITS algorithm.

    Arguments
    ---------
    graph : dict of dict
        Adjacent subword graph. graph[int][int] = float
    beta : float
        PageRank damping factor
    max_iter : int
        Maximum number of iterations
    bias : None or dict
        Bias vector
    verbose : Boolean
        If True, it shows training progress.
    sum_weight : float
        Sum of weights of all nodes in graph
    number_of_nodes : None or int
        Number of nodes in graph
    converge : float
        Minimum rank difference between previous step and current step.
        If the difference is smaller than converge, it do early-stop.

    Returns
    -------
    rank : dict
        Rank dictionary formed as {int:float}.
    """

    if not bias:
        bias = {}
    if not number_of_nodes:
        number_of_nodes = max(len(graph), len(bias))

    if number_of_nodes <= 1:
        raise ValueError(
            'The graph should consist of at least two nodes\n',
            'The node size of inserted graph is %d' % number_of_nodes
        )

    dw = sum_weight / number_of_nodes
    rank = {node: dw for node in graph.keys()}

    for num_iter in range(1, max_iter + 1):
        rank_ = _update(rank, graph, bias, dw, beta)
        diff = sum((abs(w - rank.get(n, 0)) for n, w in rank_.items()))
        rank = rank_

        if diff < sum_weight * converge:
            if verbose:
                print('\riter = %d Early stopped.' % num_iter, end='', flush=True)
            break

        if verbose:
            print('\riter = %d' % num_iter, end='', flush=True)

    if verbose:
        print('\rdone')

    return rank


def _update(rank, graph, bias, dw, beta):
    rank_new = {}
    for to_node, from_dict in graph.items():
        rank_new[to_node] = sum([w * rank[from_node] for from_node, w in from_dict.items()])
        rank_new[to_node] = beta * rank_new[to_node] + (1 - beta) * bias.get(to_node, dw)
    return rank_new


def summarize_with_keywords(texts, num_keywords=100, stopwords=None, min_count=5,
                            max_length=10, beta=0.85, max_iter=10, num_rset=-1, verbose=False):
    """
    It train KR-WordRank to extract keywords from texts.

        >>> from krwordrank.word import summarize_with_keywords

        >>> texts = [] # list of str
        >>> keywords = summarize_with_keywords(texts, num_keywords=100, min_count=5)

    Arguments
    ---------
    texts : list of str
        Each str is a sentence.
    num_keywords : int
        Number of keywords extracted from KR-WordRank
        Default is 100.
    stopwords : None or set of str
        Stopwords list for keyword and key-sentence extraction
    min_count : int
        Minimum frequency of subwords used to construct subword graph
        Default is 5
    max_length : int
        Maximum length of subwords used to construct subword graph
        Default is 10
    beta : float
        PageRank damping factor. 0 < beta < 1
        Default is 0.85
    max_iter : int
        Maximum number of iterations of HITS algorithm.
        Default is 10
    num_rset : int
        Number of R set words sorted by rank. It will be used to L-part word filtering.
        Default is -1.
    verbose : Boolean
        If True, it shows training status
        Default is False

    Returns
    -------
    keywords : dict
        Word : rank dictionary. keywords[str] = float

    Usage
    -----
        >>> from krwordrank.word import summarize_with_keywords

        >>> texts = [] # list of str
        >>> keywords = summarize_with_keywords(texts, num_keywords=100, min_count=5)
    """
    # train KR-WordRank
    wordrank_extractor = KRWordRank(
        min_count=min_count,
        max_length=max_length,
        verbose=verbose
    )

    keywords, rank, graph = wordrank_extractor.extract(texts,
                                                       beta, max_iter, num_rset=num_rset)

    # stopword filtering
    if stopwords is None:
        stopwords = {}
    keywords = {word: r for word, r in keywords.items() if not (word in stopwords)}

    # top rank filtering
    if num_keywords > 0:
        keywords = {word: r for word, r in sorted(keywords.items(), key=lambda x: -x[1])[:num_keywords]}

    return keywords


class KRWordRank:
    """Unsupervised Korean Keyword Extractor

    Implementation of Kim, H. J., Cho, S., & Kang, P. (2014). KR-WordRank:
    An Unsupervised Korean Word Extraction Method Based on WordRank.
    Journal of Korean Institute of Industrial Engineers, 40(1), 18-33.

    Arguments
    ---------
    min_count : int
        Minimum frequency of subwords used to construct subword graph
        Default is 5
    max_length : int
        Maximum length of subwords used to construct subword graph
        Default is 10
    verbose : Boolean
        If True, it shows training status
        Default is False

    Examples
    -----
        >>> from krwordrank.word import KRWordRank

        >>> texts = ['예시 문장 입니다', '여러 문장의 list of str 입니다', ... ]
        >>> wordrank_extractor = KRWordRank()
        >>> keywords, rank, graph = wordrank_extractor.extract(texts, beta, max_iter, verbose)
    """

    def __init__(self, min_count=5, max_length=10, backend='auto',
        noun_only=True, verbose=False):
        self.min_count = min_count
        self.max_length = max_length
        self.backend = backend
        self.noun_only = noun_only
        self.verbose = verbose

        self.index2vocab = None
        self.vocab2index = None
        self.counter = None

    def scan_vocabs(self, docs):
        """
        It scans subwords positioned of left-side (L) and right-side (R) of words.
        After scanning was done, KR-WordRank has index2vocab as class attribute.

        Arguments
        ---------
        docs : list of str
            Sentence list

        Returns
        -------
        counter : dict
            {(subword, 'L')] : frequency}
        """
        counter = defaultdict(int)

        for doc in docs:
            if self.noun_only:
                tokens = split_morphemes(doc, backend=self.backend)
                tokens = [token.split('/')[0] for token in tokens]
            else:
                tokens = list(doc)

            for length in range(1, self.max_length + 1):
                for start_idx in range(len(tokens) - length + 1):
                    subword = ''.join(tokens[start_idx:start_idx + length])

                    if start_idx == 0:
                        counter[(subword, 'L')] += 1
                    if start_idx + length == len(tokens):
                        counter[(subword, 'R')] += 1

        counter = {token: freq for token, freq in counter.items()
                   if freq >= self.min_count}

        self.counter = counter
        return counter

    def _build_index2vocab(self):
        """TODO: Implement this function"""
        if self.counter is None:
            raise ValueError('counter is None. Run scan_vocabs first.')

        index2vocab = {}
        vocab2index = {}

        for idx, (token, freq) in enumerate(self.counter.items()):
            index2vocab[idx] = token
            vocab2index[token] = idx

        self.index2vocab = index2vocab
        self.vocab2index = vocab2index

    def extract(self, docs, beta=0.85, max_iter=10, num_keywords=-1,
        num_rset=-1, vocabulary=None, bias=None, rset=None):
        """
        It constructs word graph and trains ranks of each node using HITS algorithm.
        After training it selects suitable subwords as words.

        Arguments
        ---------
        docs : list of str
            Sentence list.
        beta : float
            PageRank damping factor. 0 < beta < 1
            Default is 0.85
        max_iter : int
            Maximum number of iterations of HITS algorithm.
            Default is 10
        num_keywords : int
            Number of keywords sorted by rank.
            Default is -1. If the vaule is negative, it returns all extracted words.
        num_rset : int
            Number of R set words sorted by rank. It will be used to L-part word filtering.
            Default is -1.
        vocabulary : None or dict
            User specified vocabulary to index mapper
        bias : None or dict
            User specified HITS bias term
        rset : None or dict
            User specfied R set

        Returns
        -------
        keywords : dict
            word : rank dictionary. {str:float}
        rank : dict
            subword : rank dictionary. {int:float}
        graph : dict of dict
            Adjacent subword graph. {int:{int:float}}

        Examples
        -----
            >>> from krwordrank.word import KRWordRank

            >>> texts = ['예시 문장 입니다', '여러 문장의 list of str 입니다', ... ]
            >>> wordrank_extractor = KRWordRank()
            >>> keywords, rank, graph = wordrank_extractor.extract(texts, beta, max_iter, verbose)
        """
        rank, graph = self.train(docs, beta=beta, max_iter=max_iter,
                                  vocabulary=vocabulary, bias=bias)

        if rset is None:
            if num_rset < 0:
                num_rset = len(self.index2vocab)
            rset = {self.index2vocab[idx]: r for idx, r in
                    sorted(rank.items(), key=lambda x: -x[1])[:num_rset]
                    if idx in self.index2vocab}

        lset = {self.index2vocab[idx]: r for idx, r in rank.items()
                if idx in self.index2vocab}

        keywords = self._select_keywords(lset, rset)
        keywords = self._filter_subtokens(keywords)
        keywords = self._filter_compounds(keywords)

        if num_keywords > 0:
            keywords = {word: r for word, r in
                        sorted(keywords.items(), key=lambda x: -x[1])[:num_keywords]}

        return keywords, rank, graph

    def train(self, docs, beta=0.85, max_iter=10, vocabulary=None, bias=None):
        """
        It constructs word graph and trains ranks of each node using HITS algorithm.
        Use this function only when you want to train rank of subwords

        Arguments
        ---------
        docs : list of str
            Sentence list.
        beta : float
            PageRank damping factor. 0 < beta < 1
            Default is 0.85
        max_iter : int
            Maximum number of iterations of HITS algorithm.
            Default is 10
        vocabulary : None or dict
            User specified vocabulary to index mapper
        bias : None or dict
            User specified HITS bias term
            {str: float} Format

        Returns
        -------
        rank : dict
            subword : rank dictionary. {int:float}
        graph : dict of dict
            Adjacent subword graph. {int:{int:float}}
        """
        if vocabulary is not None:
            self.vocab2index = vocabulary
            self.index2vocab = {v: k for k, v in vocabulary.items()}
        elif self.index2vocab is None:
            self.scan_vocabs(docs)
            self._build_index2vocab()

        graph = self._construct_word_graph(docs)

        if bias is None:
            bias = {}

        number_of_nodes = len(self.index2vocab)
        sum_weight = sum(graph.get(i, {}).values())

        rank = hits(graph, beta, max_iter, bias,
                   sum_weight=sum_weight,
                   number_of_nodes=number_of_nodes,
                   verbose=self.verbose)

        return rank, graph

    def token2int(self, token):
        """
        Arguments
        ---------
        token : tuple
            (subword, 'L') or (subword, 'R')
            For example, ('이것', 'L') or ('은', 'R')

        Returns
        -------
        index : int
            Corresponding index
            If it is unknown, it returns -1
        """
        if self.vocab2index is None:
            return -1
        return self.vocab2index.get(token, -1)

    def int2token(self, index):
        """
        Arguments
        ---------
        index : int
            Token index

        Returns
        -------
        token : tuple
            Corresponding index formed such as (subword, 'L') or (subword, 'R')
            For example, ('이것', 'L') or ('은', 'R').
            If it is unknown, it returns None
        """
        if self.index2vocab is None:
            return None
        return self.index2vocab.get(index, None)

    def _construct_word_graph(self, docs):
        """TODO: Implement this function"""
        graph = defaultdict(lambda: defaultdict(float))

        for doc in docs:
            if self.noun_only:
                tokens = split_morphemes(doc, backend=self.backend)
                tokens = [token.split('/')[0] for token in tokens]
            else:
                tokens = list(doc)

            token_list = []
            for length in range(1, self.max_length + 1):
                for start_idx in range(len(tokens) - length + 1):
                    subword = ''.join(tokens[start_idx:start_idx + length])

                    if start_idx == 0:
                        token_list.append((subword, 'L'))
                    if start_idx + length == len(tokens):
                        token_list.append((subword, 'R'))

            token_list = self._check_token(token_list)
            token_list = self._encode_token(token_list)

            for i in range(len(token_list) - 1):
                from_node = token_list[i]
                to_node = token_list[i + 1]

                if from_node >= 0 and to_node >= 0:
                    graph[from_node][to_node] += 1

                intra_links = self._intra_link(token_list[i])
                for to_node in intra_links:
                    if to_node >= 0:
                        graph[from_node][to_node] += 1

        return graph

    def _check_token(self, token_list):
        """TODO: Implement this function"""
        return [token for token in token_list if token in self.vocab2index]

    def _encode_token(self, token_list):
        """TODO: Implement this function"""
        return [self.vocab2index.get(token, -1) for token in token_list]

    def _intra_link(self, token):
        """TODO: Implement this function"""
        if token not in self.index2vocab.values():
            return []

        subword, pos = token
        if pos == 'L':
            other_pos = 'R'
        else:
            other_pos = 'L'

        other_token = (subword, other_pos)
        if other_token in self.vocab2index:
            return [self.vocab2index[other_token]]
        return []

    @staticmethod
    def _inter_link(tokens):
        """TODO: Implement this function"""
        return list(zip(tokens[:-1], tokens[1:]))

    @staticmethod
    def _filter_subtokens(keywords):
        """TODO: Implement this function"""
        keywords_ = {}
        for word, rank in sorted(keywords.items(), key=lambda x: len(x[0]), reverse=True):
            is_subtoken = False
            for w in keywords_:
                if word in w and word != w:
                    is_subtoken = True
                    break
            if not is_subtoken:
                keywords_[word] = rank
        return keywords_

    @staticmethod
    def _select_keywords(lset, rset):
        """TODO: Implement this function"""
        keywords = {}
        lset_ = {word: rank for word, rank in lset.items() if (word, 'R') in rset}
        for word, rank in lset_.items():
            keywords[word] = rank
        return keywords

    @staticmethod
    def _filter_compounds(keywords):
        """TODO: Implement this function"""
        return keywords
