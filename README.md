# My Feed

A personal X-style news page that updates itself. You own every part of it.

## How it works (the paper-round idea)

- `feeds.json` is your **shopping list**: which sites to collect from, and how they are sorted into categories.
- `fetch_feeds.py` is the **delivery person**: visits each site's RSS feed (a plain list of its latest articles), grabs titles, summaries and preview pictures, and writes `docs/data.json`.
- `.github/workflows/update.yml` is the **alarm clock**: GitHub runs the delivery person every 3 hours for free.
- `docs/index.html` is the **shelf**: it just displays `data.json` in an X-style timeline.

## Put it online (about 15 minutes)

1. **Make a GitHub account** at github.com if you don't have one.
2. **New repository**: click + > New repository. Name it `my-feed`, set it to **Public**, leave "Add a README" unticked, and create it.
3. **Upload the files**: on the empty repo page click "uploading an existing file", drag in *everything from this folder* (keep the folder structure: `docs/`, `.github/workflows/`), then commit.
   - If the hidden `.github` folder won't upload by drag-and-drop, click Add file > Create new file, type `.github/workflows/update.yml` as the name, and paste the contents.
4. **Let the robot save files**: Settings > Actions > General > Workflow permissions > choose "Read and write permissions" > Save.
5. **Run the delivery person once**: Actions tab > "Update feed" > Run workflow. Wait about a minute until it shows a green tick. (A new file `docs/data.json` appears in the repo.)
6. **Turn on the website**: Settings > Pages > Source: "Deploy from a branch" > Branch `main`, folder `/docs` > Save.
7. After a minute your page is live at `https://YOUR-USERNAME.github.io/my-feed/`. Open it on your phone and use Share/menu > **Add to Home Screen**.

Check your understanding: after step 5, open `docs/data.json` in the repo. If you can see article titles in it, the delivery person works. If it is nearly empty, see "Fixing a source" below.

## Customize (this is the fun part)

- **Add a source**: in `feeds.json`, copy a line in `sources`, change `name`, `url` and `category`. Most sites publish RSS at `/feed`, `/rss`, or `/feed.xml`. Substack always uses `/feed` (e.g. `https://yourname.substack.com/feed`).
- **Add a category**: add an entry in `categories`. Give it `subs` if you want sub-sections like F1 has.
- **Sort into sub-sections**: each sub has `keywords`. If a headline contains one, it lands in that sub. Edit them freely.
- **Change the look**: all colours and sizes are at the top of `docs/index.html`.
- **Update speed**: change `0 */3 * * *` in `update.yml` (for example `0 * * * *` = every hour).

## Fixing a source

The page footer lists any source it couldn't reach. Open the Actions run log to see why. Usually the RSS address is wrong: open the site, look for a "RSS" link, or try adding `/feed` to the address. Some sites block automated readers, and those just get skipped.

## Good to know

- Saved and hidden posts live in your phone's browser, so they are per device.
- Only headlines, short excerpts and preview pictures are shown, and every post links to the original site. That keeps you on the right side of copyright.
