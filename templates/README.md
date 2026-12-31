# Templates

`python3 scripts/update.py --build` renders every generated page from these files. Do not hand-edit generated HTML. Change the data or the template, then rebuild.

Placeholders are `{{name}}`. Substitution is one pass, so CSS braces and letter text are left alone. A fragment file drops one trailing newline so the old line joins stay the same.

```
python3 scripts/update.py --list-templates
python3 scripts/update.py --entry-template flirt-chapter
python3 scripts/update.py --build
python3 scripts/update.py --self-test
```

## Page shells

| File | Covers |
| --- | --- |
| `html/page.html` | Home page and series contents pages. |
| `html/text-page.html` | Text extract pages: Silver and Mud, Flirt, and Aurondarklord extracts. Same shell as `page.html`. |
| `html/comic-page.html` | Comic reader pages. `viewport-fit=cover`, `comic-page` body class, and the Details toggle. |
| `html/not-found.html` | `404.html`. Stylesheet and home link are root-relative. |
| `html/text-page-body.html` | Chapter bars, `.letter` body, optional media, original-post links. |
| `html/comic-page-body.html` | Comic wrapper, frames, original or source links, optional archive note. |
| `html/comic-frame.html` | One panel: top reader bar, figure, bottom reader bar. |
| `html/external-redirect.html` | Series redirect to Royal Road or Wattpad. |
| `html/alias-redirect.html` | Former series path. Keeps the hash and rewrites the old id prefix. |
| `html/alias-entry-redirect.html` | Former entry path. Keeps the hash. |
| `html/entry-redirect-script.html` | Contents-page hash to the matching entry page. |

## Reader, media, and page fragments

| File | Covers |
| --- | --- |
| `html/reader-bar-text.html` | Text-page chapter bar. |
| `html/reader-bar-comic.html` | Comic-page reader bar, including the series-exit control. |
| `html/reader-control-link.html` | Enabled round reader button. |
| `html/reader-control-disabled.html` | Disabled round reader button. |
| `html/reader-glyph.html` | SVG inside a reader button. |
| `html/reader-count-chapter.html` | `Chapter N of M` count. |
| `html/reader-count-image.html` | `Image N of M` count. Hidden on a wide comic screen by CSS. |
| `html/letter-image.html` | Letter or comic figure. |
| `html/letter-image-tag.html` | `<img>` inside that figure. |
| `html/letter-image-link.html` | Optional link around a letter image. |
| `html/letter-video.html` | Letter or snippet video figure. |
| `html/orig-link.html` | Original-post or source-post link. |
| `html/series-link.html` | Link back to the series contents page. |
| `html/orig-paragraph.html` | `.orig` line of joined links or an archive note. |
| `html/gloss.html` | One Flirt translation control. French stays in place; English is the tooltip. |
| `html/credit-embed.html` | Hidden official embed block plus `widgets.js`. |
| `html/credit-quote.html` | One hidden tweet blockquote. |
| `html/archive-note.html` | Lost-account archive line. |
| `html/footer-permission.html` | Series footer when the letters are shown with permission. |
| `html/footer-plain.html` | Series footer otherwise. |
| `html/home-footer.html` | Home-page footer. |
| `html/byline.html` | Author byline. |
| `html/summary.html` | Entry-page summary. |
| `html/entry-intro.html` | Entry-page byline plus optional summary. |
| `html/kicker-link.html` | Header kicker link. |
| `html/progress-tags.html` | Reading-progress JSON and `progress.js`. |
| `html/comic-reader-tag.html` | `comic-reader.js` on text and comic pages. |
| `html/series-art-img.html` | Series cover or home thumbnail. |
| `html/description-paragraph.html` | One blurb or credit paragraph. |
| `html/home-card.html` | One home-page series card. |
| `html/home-section.html` | Stories or Comics group on the home page. |
| `html/home-thumb.html` | Linked home thumbnail. |
| `html/series-intro.html` | Series-page byline, cover, blurb, continue line, and jump nav. |
| `html/master-list.html` | Master chapter list link. |
| `html/home-script.html` | Home hash router. |
| `html/embed-script.html` | Lazy official embed loader for a contents page that still embeds. |
| `html/gloss-script.html` | Flirt gloss tap, hover, and keyboard behavior. |

## Series list entries

Each contents-page entry is assembled from fragments, then wrapped.

| File | Covers |
| --- | --- |
| `listings/article.html` | Article card entry: Love at Second Sight, Aurondarklord articles, Sanctuarium, BoringBattlecry. |
| `listings/paged.html` | Numbered or title-only link to an extract or comic page. |
| `listings/extract.html` | Mixed-series extract link, such as the Aurondarklord extract. |
| `listings/embed.html` | Embed short. No current series uses this; the builder still can. |
| `listings/heading-numbered.html` | Unlinked numbered heading. |
| `listings/heading-linked-numbered.html` | Linked numbered heading. |
| `listings/heading-linked-title.html` | Title-only link: Gremfoid snippets and StarAI Covers (`part` 0). |
| `listings/summary.html` | Contents-page summary. |
| `listings/article-card.html` | Article card with title and read link. |
| `listings/article-card-cover.html` | Article cover image. |
| `listings/article-missing.html` | Article entry with no stored article id. |
| `listings/article-open.html` | “Open article on X” prefix. |
| `listings/article-links.html` | Article announcement, anchor, and top links. |
| `listings/embed-block.html` | Visible official embed fallback. |
| `listings/embed-links.html` | Embed short links. |
| `listings/arc.html` | One contents-page section. |
| `listings/arc-title.html` | Section heading. |
| `listings/arc-title-id.html` | Subsection heading with an id. |
| `listings/arc-blurb.html` | Section blurb. |
| `listings/jump.html` | Jump nav when a series has more than one section. |
| `listings/jump-link.html` | One jump button. |
| `listings/shorts-anchor.html` | Legacy `#sN` or bare arc anchor. |

## Data entry templates

Copy the matching JSON into the series `chapters[]` list, or into that series sidecar. Replace the placeholders. Then run `--build`.

| File | Add this |
| --- | --- |
| `data/love-at-second-sight-article.json` | Love at Second Sight article card. |
| `data/yandere-malfoid-article.json` | Yandere Malfoid article card. |
| `data/silver-and-mud-part.json` | Silver and Mud Letters part. |
| `data/silver-and-mud-subsection-part.json` | Silver and Mud part in a later subsection. |
| `data/aurondarklord-article.json` | Aurondarklord article card. |
| `data/aurondarklord-extract.json` | Aurondarklord extract page. |
| `data/sanctuarium-article.json` | Sanctuarium article card. |
| `data/boringbattlecry-article.json` | BoringBattlecry article card. |
| `data/flirt-chapter.json` | Flirt chapter. |
| `data/harrydraconia-part.json` | HarryDraconia year part. |
| `data/harrydraconia-chapter.json` | HarryDraconia year chapter. |
| `data/dapacemdomine-part.json` | DaPacemDomine Deathly Hallows part. |
| `data/starai-part.json` | StarAI issue or New Pages part. |
| `data/starai-covers.json` | StarAI Covers (`part` 0). |
| `data/gremfoid-snippet.json` | Gremfoid snippet page. |
| `data/karla-comic.json` | Karla numbered comic page. Title is Comic N. No caption. |
| `data/gremfoid-lost-post.json` | Gremfoid archived page whose original post id was not recovered. |
| `data/embed-short.json` | Embed short, if a series uses embeds again. |
| `data/sidecar-letter.json` | Silver and Mud sidecar record. Body stays in the sidecar. |
| `data/sidecar-flirt.json` | Flirt sidecar record, including optional translations. |
| `data/sidecar-extract.json` | Mixed-series extract sidecar record. |
| `data/sidecar-comic.json` | Comic sidecar record. Caption and media only. |

## Add a text page

1. Print the chapter template, for example `python3 scripts/update.py --entry-template flirt-chapter`.
2. Insert that object into the series `chapters[]` in story order.
3. Print the sidecar template (`sidecar-flirt`, `sidecar-letter`, or `sidecar-extract`) and add the record under the latest post id in that series `letters.json`.
4. If the page has pictures or a video, run `python3 scripts/update.py --fetch-media`.
5. Run `python3 scripts/update.py --build`.

The contents page gets a `listings/paged.html` or `listings/extract.html` entry. The entry page uses `html/text-page.html` and `html/text-page-body.html`.

## Add a comic page

1. Print the part template for that series (`harrydraconia-part`, `dapacemdomine-part`, `starai-part`, `starai-covers`, `gremfoid-snippet`, `gremfoid-lost-post`, or `karla-comic`).
2. Insert it into `chapters[]` in story order.
3. Add a `sidecar-comic` record with the caption and media. For Karla's Malfoid Comics, store the media only and leave the caption off. Do not store a post body.
4. Run `--fetch-media`, then `--build`.

The contents page gets a `listings/paged.html` entry. The reader page uses `html/comic-page.html`. Desktop keeps the full-height reader without the top counter. Mobile keeps the floating bottom bar.

## Add a series list entry

1. Print the data template for that series.
2. Insert the object into `chapters[]` in story order. Article bodies stay off this site.
3. Run `python3 scripts/update.py --build`.

The builder picks the listing wrapper from the entry type: article card, paged link, extract link, or embed short.
