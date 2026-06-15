# Asset MIME Type Reference

Use this file only after asset intent is confirmed and the user asks for an asset format, file type, MIME type, or broad media/document/archive category.

Search this file for the user's format phrase or raw MIME value. Do not read the whole file unless the relevant entry cannot be found by targeted search.

## Search Rules

- Human-readable format names and aliases are case-insensitive.
- Resolve aliases first, then use the matching primary format entry.
- Use exact `term` filters on `repositoryMetadata.dc:format` for concrete MIME values.
- Use fielded `startsWith` on `repositoryMetadata.dc:format` for broad categories represented by `image/%`, `video/%`, or `audio/%`.
- If the user provides a raw MIME type, pass it through unless this file lists known equivalent variants for the same format.
- If a raw MIME appears in both a broad category and a specific format, prefer the specific format entry.

## Broad Categories

| Format name | MIME values |
|---|---|
| image, images, photo, photos, picture, pictures | `image/%` |
| video, videos | `video/%` |
| audio | `audio/%` |
| document, documents | See `DOCUMENT_MIME_TYPES` |
| archive, archives | See `ARCHIVE_MIME_TYPES` |

## Shared MIME Lists

`DOCUMENT_MIME_TYPES`:

- `application/pdf`
- `application/msword`
- `application/vnd.openxmlformats-officedocument.wordprocessingml.document`
- `application/vnd.ms-excel`
- `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- `application/vnd.ms-powerpoint`
- `application/vnd.openxmlformats-officedocument.presentationml.presentation`
- `application/rtf`
- `text/rtf`
- `application/vnd.oasis.opendocument.text`
- `application/vnd.oasis.opendocument.spreadsheet`
- `application/vnd.oasis.opendocument.presentation`
- `text/html`
- `text/plain`
- `text/csv`
- `application/postscript`
- `application/x-indesign`
- `application/vnd.adobe.indesign`
- `application/vnd.quark.quarkxpress`

`ARCHIVE_MIME_TYPES`:

- `application/x-tar-gz`
- `application/java-archive`
- `application/x-tar`
- `application/zip`
- `application/x-zip-compressed`
- `application/x-zip`
- `application/x-rar-compressed`
- `application/x-7z-compressed`

## Adobe Creative Formats

| Format name | MIME values |
|---|---|
| photoshop, psd | `image/vnd.adobe.photoshop`, `application/photoshop`, `application/psd` |
| illustrator, ai | `application/illustrator`, `application/vnd.adobe.illustrator` |
| indesign, indd | `application/x-indesign`, `application/vnd.adobe.indesign` |
| premiere | `application/x-premiere` |
| after effects | `application/x-aftereffects` |
| xd | `application/vnd.adobe.xd` |

## Common Image Formats

| Format name | MIME values |
|---|---|
| jpeg, jpg | `image/jpeg` |
| png | `image/png` |
| gif | `image/gif` |
| svg | `image/svg+xml` |
| webp | `image/webp` |
| tiff, tif | `image/tiff` |
| bmp | `image/bmp` |
| ico | `image/x-icon` |
| heic | `image/heic` |
| heif | `image/heif` |
| avif | `image/avif` |

## Raw Image Formats

| Format name | MIME values |
|---|---|
| raw | `image/x-raw`, `image/x-dcraw`, `image/x-adobe-dng`, `image/x-canon-cr2`, `image/x-canon-crw`, `image/x-nikon-nef`, `image/x-sony-arw`, `image/x-fuji-raf`, `image/x-olympus-orf`, `image/x-panasonic-rw2` |
| dng | `image/x-adobe-dng` |
| cr2 | `image/x-canon-cr2` |
| nef | `image/x-nikon-nef` |
| arw | `image/x-sony-arw` |

## Document Formats

| Format name | MIME values |
|---|---|
| pdf | `application/pdf` |
| word | `application/msword`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| doc | `application/msword` |
| docx | `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| excel | `application/vnd.ms-excel`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` |
| xls | `application/vnd.ms-excel` |
| xlsx | `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` |
| powerpoint | `application/vnd.ms-powerpoint`, `application/vnd.openxmlformats-officedocument.presentationml.presentation` |
| ppt | `application/vnd.ms-powerpoint` |
| pptx | `application/vnd.openxmlformats-officedocument.presentationml.presentation` |
| text, txt | `text/plain` |
| rtf | `application/rtf` |
| csv | `text/csv` |
| xml | `application/xml`, `text/xml` |
| json | `application/json` |
| html | `text/html` |
| markdown, md | `text/markdown` |

## Video Formats

| Format name | MIME values |
|---|---|
| mp4 | `video/mp4` |
| mov, quicktime | `video/quicktime` |
| avi | `video/x-msvideo` |
| webm | `video/webm` |
| mkv | `video/x-matroska` |
| wmv | `video/x-ms-wmv` |
| flv | `video/x-flv` |
| m4v | `video/x-m4v` |
| mpeg, mpg | `video/mpeg` |
| 3gp | `video/3gpp` |

## Audio Formats

| Format name | MIME values |
|---|---|
| mp3 | `audio/mpeg` |
| wav | `audio/wav`, `audio/x-wav` |
| aac | `audio/aac` |
| ogg | `audio/ogg` |
| flac | `audio/flac` |
| m4a | `audio/x-m4a` |
| wma | `audio/x-ms-wma` |
| aiff | `audio/aiff` |

## 3D And CAD Formats

| Format name | MIME values |
|---|---|
| 3d | `model/gltf-binary`, `model/gltf+json`, `model/obj`, `model/stl`, `model/fbx` |
| gltf | `model/gltf-binary`, `model/gltf+json` |
| glb | `model/gltf-binary` |
| obj | `model/obj` |
| stl | `model/stl` |
| fbx | `model/fbx` |
| usdz | `model/vnd.usdz+zip` |

## Archive And Compressed Formats

| Format name | MIME values |
|---|---|
| archive, archives | See `ARCHIVE_MIME_TYPES` |
| zip | `application/zip`, `application/x-zip-compressed`, `application/x-zip` |
| rar | `application/x-rar-compressed` |
| 7z | `application/x-7z-compressed` |
| tar | `application/x-tar` |
| tgz | `application/x-tar-gz` |
| jar | `application/java-archive` |
| gz | `application/gzip` |

## Font Formats

| Format name | MIME values |
|---|---|
| font, fonts | `font/ttf`, `font/otf`, `font/woff`, `font/woff2` |
| ttf | `font/ttf` |
| otf | `font/otf` |
| woff | `font/woff` |
| woff2 | `font/woff2` |

## Ebook Formats

| Format name | MIME values |
|---|---|
| epub | `application/epub+zip` |
| ebook | `application/epub+zip`, `application/pdf` |

## Aliases

| User phrase | Primary format |
|---|---|
| photoshop document, photoshop file | photoshop |
| psd file | psd |
| illustrator document, illustrator file | illustrator |
| ai file | ai |
| indesign document, indesign file | indesign |
| word document, word file | word |
| excel spreadsheet, excel file | excel |
| powerpoint presentation, powerpoint file | powerpoint |
| pdf document, pdf file | pdf |
| jpeg image | jpeg |
| jpg image | jpg |
| png image | png |
| gif image | gif |
| svg image | svg |
| raw image, raw photo, camera raw | raw |
| mp4 video | mp4 |
| quicktime video | quicktime |
| mov video | mov |
| mp3 audio | mp3 |
| wav audio | wav |
| 3d model, 3d asset | 3d |
| archive file, archive files | archive |
| zip archive | zip |

## Raw MIME Variant Expansion

When a user provides one of these raw MIME values, expand it to the equivalent values for the same format:

| Raw MIME | Equivalent MIME values |
|---|---|
| `image/vnd.adobe.photoshop` | `image/vnd.adobe.photoshop`, `application/photoshop`, `application/psd` |
| `application/photoshop` | `image/vnd.adobe.photoshop`, `application/photoshop`, `application/psd` |
| `application/psd` | `image/vnd.adobe.photoshop`, `application/photoshop`, `application/psd` |
| `application/illustrator` | `application/illustrator`, `application/vnd.adobe.illustrator` |
| `application/vnd.adobe.illustrator` | `application/illustrator`, `application/vnd.adobe.illustrator` |
| `application/x-indesign` | `application/x-indesign`, `application/vnd.adobe.indesign` |
| `application/vnd.adobe.indesign` | `application/x-indesign`, `application/vnd.adobe.indesign` |
| `application/msword` | `application/msword`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| `application/vnd.openxmlformats-officedocument.wordprocessingml.document` | `application/msword`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| `application/vnd.ms-excel` | `application/vnd.ms-excel`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` |
| `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` | `application/vnd.ms-excel`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` |
| `application/vnd.ms-powerpoint` | `application/vnd.ms-powerpoint`, `application/vnd.openxmlformats-officedocument.presentationml.presentation` |
| `application/vnd.openxmlformats-officedocument.presentationml.presentation` | `application/vnd.ms-powerpoint`, `application/vnd.openxmlformats-officedocument.presentationml.presentation` |
| `audio/wav` | `audio/wav`, `audio/x-wav` |
| `audio/x-wav` | `audio/wav`, `audio/x-wav` |
| `application/zip` | `application/zip`, `application/x-zip-compressed`, `application/x-zip` |
| `application/x-zip-compressed` | `application/zip`, `application/x-zip-compressed`, `application/x-zip` |
| `application/x-zip` | `application/zip`, `application/x-zip-compressed`, `application/x-zip` |
