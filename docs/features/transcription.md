# Transcription

Transcription, also known as speech-to-text (STT) is performed through an integration of an open-source project called [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper).

Faster-Whisper is a reimplementation of OpenAI's Whisper model using CTranslate2, which is a fast inference engine for Transformer models.

This implementation is up to 4 times faster than openai/whisper for the same accuracy while using less memory. The efficiency can be further improved with 8-bit quantization on both CPU and GPU.

---

PollyDub uses the Whisper `Base` model for transcriptions in all supported languages. Its performance is acceptable, and the accuracy is very good. Most of the time there are only minor edits needed to the transcription.

We could have used the `Small` model which is significantly larger and higher quality, but the performance is about 20-30% slower than the `Base` model on CPU-only hardware. To run the `Small` model, ideally GPUs hardware should be used instead to greatly increase performance (reduce transcription time). However, this comes at a very high cost.

When a media file is uploaded, the spoken language is detected then the transcription is performed automatically.

### Transcript Quality

Some languages transcribe better than others. A few languages have been disabled because of poor transcription quality.

The quality of converting spoken audio to text is dependant on several factors.

- Whisper language model training
- Speaker clarity
- Speaker speed
- Multiple speakers
- Background noise or music

Sometimes the Whisper model just doesn't know what the spoken word is - so it guesses phoenetically.

### Known Transcription Issues

Rare:

- Sentences not capitalized
- Sentence not ending with a period
- Words capitalized mid-sentence

Sometimes:

- Incorrect punctuation
- Words mispelled due to phoenetic similarity

## Processing Expectations

The processing time to perform a transcription is about 35% of the media duration. So if a media file is 10 minutes, it will take approximately 3.5 minutes to transcribe.

We are trying to find ways to speed up the transcription time.