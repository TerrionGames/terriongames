# Terrion Games website

GitHub Pages serves the checked-in HTML at the domain root. No runtime, API key or build service is needed. Keep the existing CNAME, legal files and public game paths intact.

## Edit and verify

From the repository root with Python 3.10 or newer:

```sh
python3 tools/build.py
python3 tools/build.py --check
python3 tools/check_site.py
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000/ and /ko/. Paths are rooted at the domain. Commit the sources and generated files together on a review branch. The old tools/translate_pages.py does in-place replacements for the previous layout. Do not run it against the generated pages.

- Edit games/lovemarble.json for verified gameplay, links and localized copy. Do not put unannounced games, internal metrics, secrets or drafts in this public repository.
- For a released game, add one JSON file in games/ with a unique id, slug, order, documented rules, appropriate localized player/device labels, real store URLs, art, privacy URL and localized copy. Include en and ko. The lowest order is featured. Other games automatically appear on both homepages, with their own detail URLs and entries in the feeds. Optional packs, screenshots and FAQ can be omitted. Supply localized images with screenCount or an explicit screenOrder. Love Marble uses screens 2–5. Keep 1 out of the gallery because the old illustration has inconsistent dice. The game URL form is /slug.html or /slug_locale.html.
- Edit ui.json for shared labels and home.json for the English and Korean site copy. guides.json holds independent activities by slug, game ID and language. Use original examples. The questions-for-couples guide also supplies the question drawer. Keep the question count and labels in sync.
- The generator writes static HTML, games.json, llms.txt, robots.txt and sitemap.xml. It never deletes retired URLs. Review replacements and redirects explicitly when retiring a page. Run check_site.py before merging and verify each new store listing manually.

## Discovery and measurement

Check that the live sitemap returns 200 after an approved release. Inspect the homepage, detail and each guide in Search Console and Bing Webmaster Tools. Confirm that the live domain and CDN allow public search crawlers. The JSON catalog and llms.txt are supplementary references. No file guarantees ranking or AI recommendations.

Existing GA4 click_appstore and click_googleplay events include app_name, page_language, button_location and link_placement. draw_question counts web prompts. game_preview_click records the jump to the game screens or a slide click, with link_placement. ai_referral records recognized referral domains or explicit source tags and excludes common paid medium tags. These signals may be absent, mislabeled or blocked. In GA4, use a session segment containing ai_referral to examine subsequent store clicks. Do not add these sessions to paid attribution totals. Store clicks do not measure installs, trials, purchases or incremental revenue.

## Assets

Illustrations adapted from the studio's Love Marble artwork. Original screenshots remain in images/. Fredoka and Nunito are Latin webfonts distributed under the accompanying SIL Open Font Licenses. App Store and Google Play badge files use the same source artwork as the previous site (Wikimedia Commons Download_on_the_App_Store_Badge.svg and Google_Play_Store_badge_EN.svg). Store marks belong to their respective owners.

The Love Marble illustration uses two transparent WebP renders of one physical die with standard opposite faces. Keep the banner background free of dice. Use the optional tools/render_dice.cpp renderer to regenerate both layers in a temporary directory, inspect them and copy them to assets/. Normal site builds only use the checked-in images.
