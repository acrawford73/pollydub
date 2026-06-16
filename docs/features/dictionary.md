# Dictionaries

## System Dictionary

The Faster-Whisper transcription service occasionally mis-transcribes words. To help mitigate this, a system-level word dictionary has be pre-loaded with words that are often mis-transcribed. The dictionary contains the word and its replacement word. This dictionary allows the system to recognize mis-transcribed words and replaces them with the correct word after a transcription. This dictionary is run for all users.

## User Dictionary

In addition to the system dictionary, you may also add word replacements you find are often mis-transcribed. The word replacements you add will be run towards your transcriptions only, on any future transcriptions.

## Interjections

These are filler words that can be removed from the transcribed or translated text. 

These are prepared per-language.

## Conjunctions

There are words that join context in a sentence. So, if these words are present the segmentation rules will not cut the subtitle where these words occur. 

These are prepared per-language.

## No Break After

If these words / letters occur in the text, the segmentation rules will not cut the subtitle after it. For example, if the text "Dr." or "Mr." occurs, the subtitle will not be cut after this text because it is a name, as in "Mr. Lastname". 

The period typically marks the end of a sentence (and the subtitle should be cut), but if these texts occur it will not be cut.

These are prepared per-language.