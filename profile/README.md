# LeMetadatarr

Python clients for media and reference sources: music, video, games, books and
specialist lexicons. They let voice assistants search and play from these
sources, and they build open datasets for speech and language work. The
datasets are in the [LeData](https://huggingface.co/LeData) organisation on
Hugging Face.

Clients return typed records. Media releases use the shared `mediavocab` schema.
The substance and language clients collect names and pronunciations, for speech
recognition, speech synthesis and entity recognition.

The [client contract](https://github.com/LeMetadatarr/.github/blob/dev/docs/client-contract.md)
holds the rules for the results, errors, requests and exports of each client.

Start with [metadatarr](https://github.com/LeMetadatarr/metadatarr) to look up
a film, series, album or book across sources. Take the client of one site from
the tables below when you need only that site.

## Install

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow tutubo
```

The **PyPI** column of each table says how to get a package.

- `yes`: install it by the name of the repository, with `--prerelease=allow`
  as above. Without the option you can get a much older version.
- `no`: it is not on PyPI. Clone the repository and run `uv pip install --prerelease=allow -e .`
  in it.
- `other`: the name on PyPI belongs to a different project. Clone the
  repository. Do not install the name from PyPI.

To install a repository from a clone, for example `pymal`:

```bash
git clone https://github.com/LeMetadatarr/pymal
cd pymal
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow -e .
```

## Across sources

| Repo | Purpose | PyPI |
| --- | --- | --- |
| [metadatarr](https://github.com/LeMetadatarr/metadatarr) | Metadata clients, a cross-source entity resolver that needs no key, and tools that tag a media library | yes |
| [media-archivist](https://github.com/LeMetadatarr/media-archivist) | Indexes, canonicalizes, and deduplicates media catalogues from YouTube, Bandcamp, SoundCloud, and Internet Archive into a typed `mediavocab` dataset | yes |

## Music

| Repo | Purpose | PyPI |
| --- | --- | --- |
| [pymusicbrainz](https://github.com/LeMetadatarr/pymusicbrainz) | MusicBrainz web service and streaming bulk data dumps | other |
| [pydiscogs](https://github.com/LeMetadatarr/pydiscogs) | Discogs monthly bulk data dumps (Artists, Labels, Masters, Releases) | no |
| [py_bandcamp](https://github.com/LeMetadatarr/py_bandcamp) | Bandcamp scraper: tracklists, credits, Creative Commons licensing | yes |
| [nuvem_de_som](https://github.com/LeMetadatarr/nuvem_de_som) | SoundCloud client | yes |
| [pymetal](https://github.com/LeMetadatarr/pymetal) | Metal Archives client | yes |
| [pyclassicalarchives](https://github.com/LeMetadatarr/pyclassicalarchives) | Classical Archives client | yes |
| [pyjazzmusicarchives](https://github.com/LeMetadatarr/pyjazzmusicarchives) | Jazz Music Archives client | no |
| [pyprogarchives](https://github.com/LeMetadatarr/pyprogarchives) | Prog Archives client | no |
| [pyrateyourmusic](https://github.com/LeMetadatarr/pyrateyourmusic) | RateYourMusic (Sonemic) scraper | no |
| [py-music-assistant](https://github.com/LeMetadatarr/py-music-assistant) | Music Assistant server API client | yes |
| [xazam](https://github.com/LeMetadatarr/xazam) | Async Shazam API client | yes |
| [pyheartradio](https://github.com/LeMetadatarr/pyheartradio) | iHeartRadio API client | yes |
| [tunein](https://github.com/LeMetadatarr/tunein) | TuneIn radio and IPTV scraper | yes |
| [radiosoma](https://github.com/LeMetadatarr/radiosoma) | SOMA FM client: typed Releases (one per encoding) and schedule data | yes |

## Video and anime

| Repo | Purpose | PyPI |
| --- | --- | --- |
| [tutubo](https://github.com/LeMetadatarr/tutubo) | YouTube scraper: channels, videos, music, podcasts, livestreams, IPTV | yes |
| [upnptube](https://github.com/LeMetadatarr/upnptube) | Casts from the YouTube apps to DLNA/UPnP renderers | no |
| [pyimdb](https://github.com/LeMetadatarr/pyimdb) | IMDb client (suggestion API, bulk datasets, page crawl) | other |
| [pymal](https://github.com/LeMetadatarr/pymal) | MyAnimeList client (anime, manga, characters, ARM cross-references) | other |
| [pyfanedit](https://github.com/LeMetadatarr/pyfanedit) | fanedit.org / IFDB scraper: typed Releases with variant kind, source format, and fan-edit lineage | yes |

## Games and ROM hacks

| Repo | Purpose | PyPI |
| --- | --- | --- |
| [pyromhacking](https://github.com/LeMetadatarr/pyromhacking) | romhacking.net (RHDN): ROM hacks, fan translations, patching utilities | no |
| [pysmwcentral](https://github.com/LeMetadatarr/pysmwcentral) | smwcentral.net public API client | no |
| [pytcrf](https://github.com/LeMetadatarr/pytcrf) | The Cutting Room Floor: unused/cut/debug game content | no |
| [pyvndb](https://github.com/LeMetadatarr/pyvndb) | VNDB (Visual Novel Database) client | other |

## Substance names

| Repo | Purpose | PyPI |
| --- | --- | --- |
| [pyerowid](https://github.com/LeMetadatarr/pyerowid) | Erowid client and dataset dumper: substance-name vocabulary | no |
| [pypsychonaut](https://github.com/LeMetadatarr/pypsychonaut) | PsychonautWiki client and dataset dumper: substance nomenclature and cross-references | no |
| [pytripsit](https://github.com/LeMetadatarr/pytripsit) | TripSit factsheet client: substance names, aliases, and interaction metadata | no |

## Books and audiobooks

| Repo | Purpose | PyPI |
| --- | --- | --- |
| [pygutenberg](https://github.com/LeMetadatarr/pygutenberg) | Project Gutenberg client (Gutendex API, public-domain text, bulk catalog) | no |
| [audiobooker](https://github.com/LeMetadatarr/audiobooker) | Public-domain audiobooks (LibriVox, LoyalBooks, Anna's Archive) | yes |

## Language

| Repo | Purpose | PyPI |
| --- | --- | --- |
| [pywiktionary](https://github.com/LeMetadatarr/pywiktionary) | Wiktionary client: definitions, pronunciations (IPA), and cross-references | other |
| [pyportaldalingua](https://github.com/LeMetadatarr/pyportaldalingua) | Portal da Língua Portuguesa client: lexicon and external ids | no |
| [pyinfopedia](https://github.com/LeMetadatarr/pyinfopedia) | Infopédia client: dictionary entries, verbs, and pronunciations | yes |
| [pymichaelis](https://github.com/LeMetadatarr/pymichaelis) | Phonetic transcriptions of the Michaelis Dicionário Escolar | no |
| [pywod](https://github.com/LeMetadatarr/pywod) | Word-of-the-day aggregator across dictionary sources | no |

## Other reference

| Repo | Purpose | PyPI |
| --- | --- | --- |
| [pytvtropes](https://github.com/LeMetadatarr/pytvtropes) | tvtropes.org scraper | no |
| [pyliveatc](https://github.com/LeMetadatarr/pyliveatc) | LiveATC.net client: ATC audio feed search, streaming, and archive/dataset export | other |
| [PyWikiHow](https://github.com/LeMetadatarr/PyWikiHow) | wikiHow client: how-to articles and step data | yes |
| [pyinspirobot](https://github.com/LeMetadatarr/pyinspirobot) | InspiroBot API client: generated inspirational images | no |

## Bulk harvesters

| Repo | Catalogue | PyPI |
| --- | --- | --- |
| [pyanilist](https://github.com/LeMetadatarr/pyanilist) | AniList anime | other |
| [pyaudiodb](https://github.com/LeMetadatarr/pyaudiodb) | TheAudioDB artists | no |
| [pycmudict](https://github.com/LeMetadatarr/pycmudict) | CMU Pronouncing Dictionary | no |
| [pydeezer](https://github.com/LeMetadatarr/pydeezer) | Deezer artists | other |
| [pygames](https://github.com/LeMetadatarr/pygames) | Steam and RAWG games | no |
| [pylastfm](https://github.com/LeMetadatarr/pylastfm) | Last.fm artists | other |
| [pyopenlibrary](https://github.com/LeMetadatarr/pyopenlibrary) | Open Library books | no |
| [pypodcast](https://github.com/LeMetadatarr/pypodcast) | ListenNotes and PodcastIndex podcasts | no |
| [pysubstance](https://github.com/LeMetadatarr/pysubstance) | Drug registries: national, ATC/INN, FDA, EMA, DrugBank, ChEMBL, PubChem | no |
| [pytidal](https://github.com/LeMetadatarr/pytidal) | Tidal albums, tracks and artists | other |
| [pytmdb](https://github.com/LeMetadatarr/pytmdb) | TMDB films and TV | no |
| [pytvmaze](https://github.com/LeMetadatarr/pytvmaze) | TVmaze shows | other |
| [pywikidata](https://github.com/LeMetadatarr/pywikidata) | Wikidata entities | other |

These collect a whole catalogue into a dataset and run on
[harvestkit](https://github.com/LeMetadatarr/harvestkit). To look up single
items, use metadatarr.

## Tools

| Repo | Purpose | PyPI |
| --- | --- | --- |
| [unblock_requests](https://github.com/LeMetadatarr/unblock_requests) | `requests.Session` subclass that bypasses Cloudflare via curl_cffi, FlareSolverr, or the Wayback Machine | yes |
| [anon_requests](https://github.com/LeMetadatarr/anon_requests) | Anonymous / proxy-rotated requests | yes |
| [sitemapper](https://github.com/LeMetadatarr/sitemapper) | Site discovery and URL enumeration (sitemap.xml, robots.txt, crawl fallback) | other |
| [harvestkit](https://github.com/LeMetadatarr/harvestkit) | Engine for resumable bulk harvests: checkpoint, manifest and publication | yes |

## AI transparency

Most of the scrapers in this organization were written with AI assistance
(Anthropic Claude), with human review. Dataset cards on
[LeData](https://huggingface.co/LeData) document how each dataset was
collected and processed.
