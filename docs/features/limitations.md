# System Limitations

There are a few limitations of the platform.

## CPU

- All features of the platform use CPU hardware resources. GPU hardware provides the best performance for running language models and encoding video, but that comes at a significant price.

- The platform is very CPU intensive. Fewer CPU cores are used to process each feature in order to allow more simultaneous requests. This means the system overall feels slower than it should. The platform can scale with additional nodes for parallel processing.

## Ollama AI/ML

- Ollama is extremely CPU intensive. Ideally, Ollama should be placed on separate redundant hosts to handle more processing requests. When a summary generation is started, the Ollama service uses all CPU cores of the host by default. Ollama can be forced to use a fixed number of CPU cores so that summary generations are able to run in parallel. However, this means each individual summary generation will take longer.

## Transcription

- Transcriptions are not 100% accurate. However, shorter clips with clear speech and higher bitrates may reach 100% perfection. It is possible, but not expected.

- Whisper is very good at transcription but it occasionally misspells words. Sometimes English words that are phoenetically the same, may be misspelled. It could be an issue that the model is not trained on a word, so it guesses. Also, the spoken audio may not be clear enough (speaking too fast, too low, background noise).

- Words and phrases may not be transcribed consistently correct each time.

- To mitigate misspelled words, users are given a replacement dictionary they can use to add words and phrases that are often incorrectly transcribed. Longer phrases are replaced first, then the shorter ones. After transcription, words and phrases are replaced with those replacements in the user's dictionary.

## Translation

- Translations are not 100% accurate.

- Translation may not consider context, but sometimes it does.

- Occasionally translated words may be misspelled.

- Even Google Translations are not perfect.

## Use Cases

- Personal, Small Businesses, or Enterprises may use the platform to greatly reduce the time it takes to create a transcript from video or audio content.

- The platform transcription and translation features SHOULD NOT be used for medical or legal purposes; it is simply not accurate enough for those users who depend on 100% accuracy.

- If a medical or legal professional decides to use this platform, then it is their responsibility to manually verify the accuracy of all text produced by the platform.

- Any text produced by transcriptions or translations MUST be manually reviewed by a human. There are almost always minor edits needed to be made.

- Edits to the transcriptions or translations should be performed before downloading transcripts, downloading translations, creating audio dubs, or video encodes with subtitles.