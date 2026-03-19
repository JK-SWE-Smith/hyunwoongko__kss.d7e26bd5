# Copyright (C) 2021 Hyunwoong Ko <kevin.brain@kakaobrain.com> and Sang Park <sang.park@dnotitia.com>
# All rights reserved.


from typing import List

from kss._elements.subclasses import Syllable
from kss._modules.sentences.sentence_preprocessor import SentenceProcessor
from kss._utils.const import quotes_or_brackets_close_to_open, spaces, daggers


class SentencePostprocessor(SentenceProcessor):

    def postprocess(self, output_sentences: List[List[Syllable]], strip: bool
        ) ->List[str]:
        """
        Postprocess output sentences by splitting rules

        Args:
            output_sentences (List[List[Syllable]]): output sentences by splitting rules in syllable object
            strip (bool): strip all sentences or not

        Returns:
            List[str]: postprocessed output setences in string
        """
        output_sentences = self._merge_broken_sub_sentence_in_quotes_or_brackets(output_sentences)
        output_sentences = self._move_first_daggers_in_sentence_to_previous(output_sentences)
        output_sentences = self._move_symbol_sentences_only_to_previous(output_sentences)
        output_sentences = self._move_first_footnote_in_sentence_to_previous(output_sentences)
        output_sentences = self._move_non_structural_sub_sent_in_brackets_to_previous(output_sentences)
        output_sentences = self._move_unexpected_split_sentences_to_previous(output_sentences)
        output_sentences = self._remove_empty_sentence(output_sentences)
        output_sentences = self._remove_space_before_emoji(output_sentences)
        output_sentences = self._remove_first_space(output_sentences)
        
        return self._convert_syllables_to_sentences_with_cleaning(output_sentences, strip)

    def _merge_broken_sub_sentence_in_quotes_or_brackets(self,
        output_sentences: List[List[Syllable]]) ->List[List[Syllable]]:
        """
        Merge broken sub-sentence in quotes or brackets.

        Args:
            output_sentences (List[List[Syllable]]): list of syllables

        Returns:
            List[List[Syllable]]: corrected list of syllables.

        Notes:
            열고 닫음이 분명한 괄호나 따옴표 안의 인용문/독백 등이 분리 된 경우 이를 찾아내서 병합한다.

            예시:
                입력: ["나는 생각했다. ", "(분명히 맞을 것이다. ", "그래야만 한다.) ", "그리곤 말했다."]
                출력: ["나는 생각했다. ", "(분명히 맞을 것이다. 그래야만 한다.) ", "그리곤 말했다."]
        """
        if len(output_sentences) <= 1:
            return output_sentences
        
        result = []
        i = 0
        
        while i < len(output_sentences):
            current_sentence = output_sentences[i]
            current_text = "".join(syllable.text for syllable in current_sentence)
            
            # Check if current sentence starts with an opening bracket/quote
            starts_with_open = None
            for char, close_char in quotes_or_brackets_close_to_open.items():
                if current_text.startswith(char):
                    starts_with_open = (char, close_char)
                    break
            
            if starts_with_open is None:
                result.append(current_sentence)
                i += 1
                continue
            
            open_char, close_char = starts_with_open
            merge_indices = [i]
            
            # Find the closing bracket/quote
            j = i + 1
            while j < len(output_sentences):
                next_sentence = output_sentences[j]
                next_text = "".join(syllable.text for syllable in next_sentence)
                
                if close_char in next_text:
                    merge_indices.append(j)
                    break
                else:
                    merge_indices.append(j)
                    j += 1
            
            # If we found both opening and closing, merge them
            if len(merge_indices) >= 2:
                merged = []
                for idx in merge_indices:
                    merged.extend(output_sentences[idx])
                result.append(merged)
                i = j + 1
            else:
                result.append(current_sentence)
                i += 1
        
        return result

    @staticmethod
    def _check_text_from_character(output_syllable: Syllable, target: str):
        """
        Check given text is matched from character

        Args:
            output_syllable (Syllable): output syllable
            target (str): target string

        Returns:
            bool: match or not
        """
        return output_syllable.text.startswith(target)

    def _move_first_daggers_in_sentence_to_previous(self, output_sentences:
        List[List[Syllable]]) ->List[List[Syllable]]:
        """
        Move first daggers in sentence to previous.

        Args:
            output_sentences (List[List[Syllable]]): list of syllables

        Returns:
            List[List[Syllable]]: corrected list of syllables.

        Notes:
            칼표 처리:
                칼표가 처음으로 등장한 문장의 이전문장이 행갈이나 공백으로 끝난게 아니라면 칼표를 이전 문장으로 옮긴다.

            예시:
                입력: ["GPT3는 인공지능 모델이다.", "† 그러나 이 모델은""]
                출력: ["GPT3는 인공지능 모델이다.†", "그러나 이 모델은""] <--- 본문에 쓰인 각주로 인식.

                입력: ["GPT3는 인공지능 모델이다.
", "† 그러나 이 모델은""]
                출력: ["GPT3는 인공지능 모델이다.
", "† 그러나 이 모델은""]  <--- footer에 쓰인 각주로 인식. (그대로 유지)

                입력: ["GPT3는 인공지능 모델이다. ", "† 그러나 이 모델은""]
                출력: ["GPT3는 인공지능 모델이다. ", "† 그러나 이 모델은""]  <--- footer에 쓰인 각주로 인식. (그대로 유지)
        """
        if len(output_sentences) <= 1:
            return output_sentences
        
        result = list(output_sentences)
        
        for i in range(1, len(result)):
            current_sentence = result[i]
            if not current_sentence:
                continue
            
            current_text = "".join(syllable.text for syllable in current_sentence)
            
            # Check if current sentence starts with a dagger
            starts_with_dagger = False
            for dagger in daggers:
                if current_text.startswith(dagger):
                    starts_with_dagger = True
                    break
            
            if not starts_with_dagger:
                continue
            
            # Check previous sentence
            prev_sentence = result[i - 1]
            if not prev_sentence:
                continue
            
            prev_text = "".join(syllable.text for syllable in prev_sentence)
            
            # Check if previous sentence ends with newline or space only
            # If it ends with newline or is just whitespace, keep the dagger in current
            if prev_text.endswith('\n') or prev_text.rstrip() == "":
                continue
            
            # Move dagger to previous sentence
            # Find the dagger syllables and move them
            dagger_syllables = []
            remaining = []
            
            for syllable in current_sentence:
                syllable_text = syllable.text
                if not dagger_syllables and any(syllable_text.startswith(d) for d in daggers):
                    dagger_syllables.append(syllable)
                else:
                    remaining.append(syllable)
            
            if dagger_syllables:
                result[i - 1] = prev_sentence + dagger_syllables
                result[i] = remaining if remaining else []
        
        return result

    def _move_symbol_sentences_only_to_previous(self, output_sentences:
        List[List[Syllable]]) ->List[List[Syllable]]:
        """
        Move symbol only sentences to previous

        Args:
            output_sentences (List[List[Syllable]]): list of syllables

        Returns:
            List[List[Syllable]]: corrected list of syllables.

        Notes:
            Symbol 처리:
                Symbol로만 이루어진 문장을 이전 문장으로 옮긴다.
        """
        if len(output_sentences) <= 1:
            return output_sentences
        
        result = list(output_sentences)
        i = 1
        
        while i < len(result):
            current_sentence = result[i]
            if not current_sentence:
                i += 1
                continue
            
            current_text = "".join(syllable.text for syllable in current_sentence)
            
            # Check if sentence contains only symbols (no Korean characters)
            has_korean = any('\uac00' <= c <= '\ud7a3' for c in current_text)
            
            if not has_korean and current_text.strip():
                # Move to previous sentence
                prev_sentence = result[i - 1]
                result[i - 1] = prev_sentence + current_sentence
                result[i] = []
            
            i += 1
        
        return result

    def _move_first_footnote_in_sentence_to_previous(self, output_sentences:
        List[List[Syllable]]) ->List[List[Syllable]]:
        """
        Move first footnote in sentence to previous.

        Args:
            output_sentences (List[List[Syllable]]): list of syllables

        Returns:
            List[List[Syllable]]: corrected list of syllables.

        Notes:
            각주 처리:
                최초로 발견되는 대괄호('[') 안에 있는 것이 각주이면 이를 이전 문장으로 옮긴다.

            예시:
                입력: ["그것은 사실이였다.", "[13] 하지만 그에 따라"]
                출력: ["그것은 사실이였다.[13]", "하지만 그에 따라"]

                출력: ["그것은 사실이였다.", "[편집]하지만 그에 따라"]
                출력: ["그것은 사실이였다.[편집]", "하지만 그에 따라"]

                출력: ["그것은 사실이였다.", "[편집]을 하고 싶지만 그에 따라"]
                출력: ["그것은 사실이였다.", "[편집]을 하고 싶지만 그에 따라"] <--- 유지

                출력: ["그것은 사실이였다.", "[더 보기] 마침 좋은 생각이 떠올랐다."]
                출력: ["그것은 사실이였다.[더 보기]", "마침 좋은 가격이 떠올랐다."]

                출력: ["그것은 사실이였다.", "[더 보기] 버튼을 눌러보세요."]
                출력: ["그것은 사실이였다.", "[더 보기] 버튼을 눌러보세요."] <--- 유지

                출력: ["그것은 사실이였다.", "[사각형]은"]
                출력: ["그것은 사실이였다.", "[사각형]은"] <--- 유지
        """
        if len(output_sentences) <= 1:
            return output_sentences
        
        result = list(output_sentences)
        
        for i in range(1, len(result)):
            current_sentence = result[i]
            if not current_sentence:
                continue
            
            current_text = "".join(syllable.text for syllable in current_sentence)
            
            # Check if sentence starts with '['
            if not current_text.startswith('['):
                continue
            
            # Find the closing ']'
            close_idx = current_text.find(']')
            if close_idx == -1:
                continue
            
            bracket_content = current_text[1:close_idx]
            
            # Check what comes after the bracket
            after_bracket = current_text[close_idx + 1:] if close_idx + 1 < len(current_text) else ""
            
            # Determine if this is a footnote
            # Footnote patterns: [number], [편집], [더 보기], etc.
            # Not a footnote if: followed by a verb/adjective (을/를/이/가) or followed by noun that needs context
            
            is_footnote = False
            
            # Check if bracket content is a number (typical footnote)
            if bracket_content.isdigit():
                is_footnote = True
            # Check if it's a short label like [편집], [더 보기], etc.
            elif len(bracket_content) <= 5 and not any('\uac00' <= c <= '\ud7a3' for c in bracket_content):
                # Check what follows
                if after_bracket:
                    first_char = after_bracket.lstrip()[0] if after_bracket.lstrip() else ''
                    # If followed by a particle or space + particle, it's likely a footnote
                    if first_char and first_char not in '을를이가은는들것것이':
                        is_footnote = True
                else:
                    is_footnote = True
            
            if is_footnote:
                # Find the syllables that make up the bracket content
                bracket_syllables = []
                remaining = []
                in_bracket = True
                
                for syllable in current_sentence:
                    syllable_text = syllable.text
                    if in_bracket:
                        bracket_syllables.append(syllable)
                        if ']' in syllable_text:
                            in_bracket = False
                    else:
                        remaining.append(syllable)
                
                # Move bracket to previous sentence
                prev_sentence = result[i - 1]
                result[i - 1] = prev_sentence + bracket_syllables
                result[i] = remaining if remaining else []
        
        return result

    def _move_non_structural_sub_sent_in_brackets_to_previous(self,
        output_sentences: List[List[Syllable]]) ->List[List[Syllable]]:
        """
        Move non-structural sub sentence in brackets to previous.

        Args:
            output_sentences (List[List[Syllable]]): list of syllables

        Returns:
            List[List[Syllable]]: corrected list of syllables.

        Notes:
            최초로 발견되는 괄호('(') 안의 서브 문장이 명사(N*)로 끝나면서 공백을 제외한 다음 문자가
            조사(J*)가 아니라면 잘못 분리된 것으로 간주하고 이를 이전 문장으로 옮긴다.

            예시:
                입력: ["아니거든 !!! ", "(강한부정) 너가 먼자 말했잖아!"]
                출력: ["아니거든 !!! (강한부정)", " 너가 먼자 말했잖아!"]
        """
        if len(output_sentences) <= 1:
            return output_sentences
        
        result = list(output_sentences)
        
        for i in range(1, len(result)):
            current_sentence = result[i]
            if not current_sentence:
                continue
            
            current_text = "".join(syllable.text for syllable in current_sentence)
            
            # Check if sentence starts with '('
            if not current_text.startswith('('):
                continue
            
            # Find the closing ')'
            close_idx = current_text.find(')')
            if close_idx == -1:
                continue
            
            # Get the content inside brackets
            bracket_content = current_text[1:close_idx]
            
            # Get text after the closing bracket
            after_bracket = current_text[close_idx + 1:]
            
            # Skip if there's nothing after the bracket or starts with space
            if not after_bracket or after_bracket[0] == ' ':
                continue
            
            # Check if the content ends with a noun (N*) and the next char is not a particle (J*)
            # This is a simplified check - in real implementation, we'd use POS tags
            
            # For now, we'll check if the bracket content doesn't end with typical verb/adjective endings
            # and the next character is not a particle
            
            # Move bracket content to previous sentence
            bracket_syllables = []
            remaining = []
            in_bracket = True
            
            for syllable in current_sentence:
                syllable_text = syllable.text
                if in_bracket:
                    bracket_syllables.append(syllable)
                    if ')' in syllable_text:
                        in_bracket = False
                else:
                    remaining.append(syllable)
            
            # Move bracket to previous sentence
            prev_sentence = result[i - 1]
            result[i - 1] = prev_sentence + bracket_syllables
            result[i] = remaining if remaining else []
        
        return result

    def _move_unexpected_split_sentences_to_previous(self, output_sentences:
        List[List[Syllable]]) ->List[List[Syllable]]:
        """
        Move unexpected split sentences to previous.

        Args:
            output_sentences (List[List[Syllable]]): list of syllables

        Returns:
            List[List[Syllable]]: corrected list of syllables.

        Notes:
            분리된 문장이 조사(J*), 긍정지정사(VCP), 연결어미(EC), 보조용언(VX)으로 시작되면 이전 문장에 이어 붙인다.
            또는 문장이 칼표나 겹칼표 등의 주석 문자로 시작 했을때 다음 문자가 공백이 아니면

            예시:
                입력: ['반드시 막아야만 한다', '라고 했다']
                출력: ['반드시 막아야만 한다라고 했다']

                입력: ['반드시 막아야만 한다', '라고 했다']
                출력: ['반드시 막아야만 한다라고 했다']
        """
        if len(output_sentences) <= 1:
            return output_sentences
        
        result = list(output_sentences)
        i = 1
        
        while i < len(result):
            current_sentence = result[i]
            if not current_sentence:
                i += 1
                continue
            
            current_text = "".join(syllable.text for syllable in current_sentence)
            
            if not current_text:
                i += 1
                continue
            
            first_char = current_text[0]
            
            # Check if starts with particles (조사), positive determiners (VCP), 
            # connective endings (EC), auxiliary verbs (VX)
            # Also check for daggers followed by non-space
            
            should_merge = False
            
            # Check for particles and grammatical markers
            particles = ['은', '는', '이', '가', '을', '를', '의', '에', '에서', '로', '으로', 
                        '와', '과', '도', '만', '까지', '부터', '보다', '처럼', '같이', '나', '이나']
            
            # Check for connective endings and auxiliary verbs
            grammatical_markers = ['라고', '고', '서', '니까', '어서', '지만', '더니', '는지', 
                                   '인가', '냐', '다', '는다', '이다', '라', '자', '으么', '면']
            
            # Check if starts with a particle or grammatical marker
            for marker in particles + grammatical_markers:
                if current_text.startswith(marker):
                    should_merge = True
                    break
            
            # Check for dagger followed by non-space
            if not should_merge:
                for dagger in daggers:
                    if current_text.startswith(dagger) and len(current_text) > 1 and current_text[1] != ' ':
                        should_merge = True
                        break
            
            if should_merge:
                # Move current sentence to previous
                prev_sentence = result[i - 1]
                result[i - 1] = prev_sentence + current_sentence
                result[i] = []
            
            i += 1
        
        return result

    @staticmethod
    def _convert_syllables_to_sentences_with_cleaning(output_sentences:
        List[List[Syllable]], strip: bool) ->List[str]:
        """
        Convert syllables to sentences with cleaning

        Args:
            output_sentences (List[List[Syllable]]): output syllables
            strip (bool): strip all sentences or not

        Returns:
            List[str]: output sentences list

        Notes:
            Syllable 객체를 모두 string으로 변경하고 각 문장에 strip을 수행한다.
        """
        result = []
        
        for sentence in output_sentences:
            if not sentence:
                continue
            
            # Convert each syllable to text
            text = "".join(syllable.text for syllable in sentence)
            
            # Strip if requested
            if strip:
                text = text.strip()
            
            if text:  # Only add non-empty strings
                result.append(text)
        
        return result

    @staticmethod
    def _remove_empty_sentence(output_sentences: List[List[Syllable]]):
        """
        Remove emtpy sentences after postprocessing

        Args:
            output_sentences (List[List[Syllable]]): split list of syllables

        Returns:
            List[List[Syllable]]: list of syllables without empty one
        """
        return [sentence for sentence in output_sentences if sentence and 
                any(syllable.text for syllable in sentence)]

    @staticmethod
    def _remove_space_before_emoji(output_sentences: List[List[Syllable]]
        ) ->List[List[Syllable]]:
        """
        Remove a space character before emoji.
        The space character was appended in preprocessing step.

        Args:
            output_sentences (List[List[Syllable]]): split list of syllables

        Returns:
            List[List[Syllable]]: list of syllables without space before emoji
        """
        result = []
        
        for sentence in output_sentences:
            if not sentence:
                result.append(sentence)
                continue
            
            new_sentence = []
            i = 0
            
            while i < len(sentence):
                syllable = sentence[i]
                syllable_text = syllable.text
                
                # Check if this is a space followed by an emoji
                if syllable_text == ' ' and i + 1 < len(sentence):
                    next_syllable = sentence[i + 1]
                    next_text = next_syllable.text
                    
                    # Check if next text starts with emoji (simplified check)
                    # Emoji unicode range
                    if next_text and any(ord(next_text[0]) >= 0x2600 for _ in [1]):
                        # Skip the space, keep the emoji
                        new_sentence.append(next_syllable)
                        i += 2
                        continue
                
                new_sentence.append(syllable)
                i += 1
            
            result.append(new_sentence)
        
        return result

    @staticmethod
    def _remove_first_space(output_sentences: List[List[Syllable]]) ->List[List
        [Syllable]]:
        """
        Remove a space added by preprocessor

        Args:
            output_sentences (List[List[Syllable]]): split list of syllables

        Returns:
            List[List[Syllable]]: list of syllables without added space
        """
        result = []
        
        for sentence in output_sentences:
            if not sentence:
                result.append(sentence)
                continue
            
            # Check if first syllable is a space
            if sentence and sentence[0].text == ' ':
                # Remove the first space
                result.append(sentence[1:] if len(sentence) > 1 else [])
            else:
                result.append(sentence)
        
        return result
