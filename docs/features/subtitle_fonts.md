# Subtitle Fonts

Every language has a default font, font style, and font size assigned to it. The subtitle text rendered into HardSub videos use the default font.

Users may select a different font for a given language in the `Subtitle Fonts` menu.

Select the Language and the overriding font, style, and size.

## Adding additional fonts

More fonts may be added to the system. The font name, style, and size is configured in the Django administration site. The font name must be the same name as the font filename, but without spaces, and without the file extension.

Font packages are usually *.zip files. The zip file must be extracted, then the extracted folder is uploaded to the `/home/django/.fonts` directory.

If the font is a single file, the create a new folder in `/home/django/.fonts`, using the font name as the folder name. Then copy the font file into that folder.

## Future

There are a lot of opportunities to improve the visual appeal of subtitles (not implemented yet):

- Color variations
- Background transparency
- White on black, black on white
- Drop shadow
- Word tracking with a marker (bold, box, underline)