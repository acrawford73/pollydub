# Profanity

Offensive and swear words & phrases can be redacted when any text information is extracted from the system.

## Redactions

Profanity is redacted when:

- Transcription and Translation files are downloaded. This includes Word, Text, SRT, and VTT files.
- HardSub, SoftSub, and MultiSub video encodes are created.

Profanity is not redacted:

- When viewing Transcriptions and Translations on the website.
- When audio dubs are generated. (hope to implement in future release, beep)

## Filter Formats

The profanity filter format is set in the user's profile. The default is disabled.

There are five filter formats to choose from:

- \*\*\*\*
- f\*\*\*
- f\*\*k
- \[\*\*\*\*\]
- \[\_\_\_\_\]

## Profanity Word Lists

Up to 100 words per language are loaded into the system from fixture templates.

Navigate to the `Profanity` menu to add new words or phrases. Additional words may be added to any supported language.