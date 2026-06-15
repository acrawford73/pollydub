# Transcription

Transcription, also known as speech-to-text (STT) is performed by an integrated third-party service called [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper).

Faster-Whisper is a reimplementation of OpenAI's Whisper model using CTranslate2, which is a fast inference engine for Transformer models.

This implementation is up to 4 times faster than openai/whisper for the same accuracy while using less memory. The efficiency can be further improved with 8-bit quantization on both CPU and GPU.

---

PollyDub uses the Whisper `Base` model for transcriptions in all supported languages.

When a media file is uploaded, the spoken language is detected then the transcription is performed automatically.

Many languages transcribe better than others. A few languages have been disabled because of poor transcription quality.

## Processing Expectations

The processing time to perform a transcription is about 35% of the media duration. So if a media file is 10 minutes, it will take approximately 3.5 minutes to transcribe.

We are trying to find ways to speed up the transcription time.