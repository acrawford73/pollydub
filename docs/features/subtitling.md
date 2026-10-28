# Subtitle Generation

Subtitles are automatically generated for audio and video media after the initial transcription is complete. Users can then create subtitled video using the Encode feature, which embeds subtitles into the original video media as HardSub or SoftSub subtitles. After two or more translations have completed, videos with MultiSub subtitles may be generated.

## Transcription and Translation Sources

Subtitles are prepared using the segment and word data derived from transcriptions or translations. Each segment and each word has a millisecond-based start and end timestamp.

## Timing Alignment

After transcription, where initial segment and word timings are acquired, WhisperX is used to further improve word timing alignment with the spoken audio. WhisperX also makes several improvements to accuracy of the initial transcription, such as: punctuation, hyphenation, numbers, etc.

## Subtitle Editing

The platform does not support subtitle editing at this time, but will be supported in a future release.

## Subtitle Formats

Subtitles may be downloaded as SRT or VTT formatted files.

These downloadable files can be imported into a subtitle editor and modified where needed.

The modified subtitles can be embedded into the original video with a subtitle merge tool, or with your own video editing software.

## Subtitle Segmentation Rules

The platform uses several criterias when preparing subtitle segments:

- Max chars
- Max time
- One sentence, one segment
- No break after words ('Dr.', 'Mr.') (per language)
- Conjunctions (per language)
- Replacement dictionaries, to correct repeated mis-transcribed words (per language)
- Profanity filtering (per language)

## Future

- Diarization: identify individual speakers