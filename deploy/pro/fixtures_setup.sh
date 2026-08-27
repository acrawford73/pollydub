#!/bin/sh

### ------------------------------------------------------------------------
### !!! WARNING !!! ONLY RUN THIS SCRIPT AT INITIAL INSTALLATION !!!
### ------------------------------------------------------------------------
### It restores the database models to initial values.
### It will wipe out any additional values added after the project setup!
### ------------------------------------------------------------------------

## Deploy project defaults to database by importing fixture data

python manage.py loaddata core/fixtures/core/loggerconfig.json

python manage.py loaddata custom_auth/fixtures/custom_auth/suspensionreason.json

python manage.py loaddata downloads/fixtures/downloads/platform.json

python manage.py loaddata encodes/fixtures/encodes/encodeprofile.json

python manage.py loaddata files/fixtures/files/mediastatus.json
python manage.py loaddata files/fixtures/files/mediaformat.json
python manage.py loaddata files/fixtures/files/contenttype.json

python manage.py loaddata languages/fixtures/languages/fontstyle.json
python manage.py loaddata languages/fixtures/languages/font.json
#python manage.py loaddata languages/fixtures/languages/fontmap.json
python manage.py loaddata languages/fixtures/languages/language.json

python manage.py loaddata dubs/fixtures/dubs/dubengine.json
python manage.py loaddata dubs/fixtures/dubs/dubmap.json
python manage.py loaddata dubs/fixtures/dubs/voice.json
python manage.py loaddata dubs/fixtures/dubs/dubtype.json

python manage.py loaddata transcriptions/fixtures/transcriptions/alignmentmodel.json

python manage.py loaddata translations/fixtures/translations/whispermodel.json
python manage.py loaddata translations/fixtures/translations/argosmodel.json
python manage.py loaddata translations/fixtures/translations/translationengine.json
python manage.py loaddata translations/fixtures/translations/translationmap.json

python manage.py loaddata dictionaries/fixtures/dictionaries/dictionary.json
python manage.py loaddata dictionaries/fixtures/dictionaries/interjection.json
python manage.py loaddata dictionaries/fixtures/dictionaries/nobreakafter.json
python manage.py loaddata dictionaries/fixtures/dictionaries/conjunction.json
python manage.py loaddata dictionaries/fixtures/dictionaries/profanityphrase.json
python manage.py loaddata dictionaries/fixtures/dictionaries/profanityfilter.json
python manage.py loaddata dictionaries/fixtures/dictionaries/namecase.json
python manage.py loaddata dictionaries/fixtures/dictionaries/abbreviation.json

# python manage.py loaddata metrics/fixtures/metrics/metricapp.json