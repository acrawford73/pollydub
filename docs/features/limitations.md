# System Limitations

The PollyDub system has a few limitations highlighted below.

## CPU

- All features of the platform use CPU hardware resources. Although GPU hardware provides the best performance for running language models and encoding video, but it comes at a significant price, $10,000's per month.

- The system is very CPU intensive. Fewer CPU cores are used to process each feature in order to allow more simultaneous requests. This means the system overall feels slower than it should. The platform can scale with additional nodes for parallel processing.

## Ollama AI/ML

- Ollama is extremely CPU intensive. Ollama needs to be setup on N+ hosts to handle the processing load. When a summary generation is started, the Ollama service uses all CPU cores of the host by default. Ollama can be forced to use a fixed number of CPU cores so that summary generations are able to run in parallel. However, by reducing the number of CPU cores per summary, then each individual summary generation takes longer.

- Ideally, Ollama should be run with GPU hardware.

## Transcription

- Transcriptions are not 100% accurate. However, shorter clips with clear speech may reach 100% perfection. It is possible, we have seen it happen, but it isn't expected.

- Whisper is very good at transcription but it occasionally misspells words. Sometimes English words that are phoenetically the same, are incorrectly used. It could be an issue that the model is not trained on a word, so it guesses. Also, the spoken audio may not be clear enough (speaking too fast, too low, background noise, etc.).

- Words and phrases may not be transcribed consistently correct each time. Misspelled words may be misspelled differently as well.

- To mitigate misspelled words, users are given a replacement dictionary they can use to add words and phrases that are often incorrectly transcribed in the same way. Longer phrases are replaced first, then the shorter phrases. After transcription, words and phrases are replaced with those replacements in the user's dictionary.

## Translation

- Translations are not 100% accurate.

- Translation is not able to always understand the cultural context of the text.

- Translated words may be misspelled, but that is rare.

## Use Cases

- Personal or Small Businesses may use the platform to greatly reduce the time it takes to create a transcript from video or audio content.

- The platform transcription and translation features SHOULD NOT be used for medical or legal purposes; it is simply not accurate enough for those users who depend on 100% accuracy.

- Use of this platform for Medical or Legal purposes is not recommended due to lack of testing. If a medical or legal professional decides to use this platform, then it is their responsibility to manually verify the accuracy of all text produced.

- ALL text produced by transcriptions or translations MUST be manually reviewed by a human. There are almost always minor edits needed to be made.

- Edits to the transcriptions or translations should be performed BEFORE creating audio dubs, and video encodes with subtitles.