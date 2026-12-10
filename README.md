# OpenID Specifications Dashboard (prototype)

A dashboard of every specification published at <https://openid.net/specs/>:
specification status (Draft → Implementer's Draft → Final, with any errata sets), the latest
approved document, the latest revision, the working group, the editors, and the full revision history.

Two parts, no build step:

| Path | What it is |
|---|---|
| `crawler/build_data.py` | Crawls the specs directory, reads each HTML file, writes `public/data/specs.json`. Python 3.9+, standard library only. |
| `crawler/descriptions.json` | One-line spec descriptions, maintained by hand (see [Descriptions](#descriptions)). |
| `public/` | Static site (`index.html`, `app.js`, `styles.css`) that renders the JSON. Host it anywhere. |

## Run locally

```bash
python3 crawler/build_data.py
```

```bash
python3 -m http.server 8765 --directory public
```

Then open <http://localhost:8765>. The first crawl downloads all ~950 HTML files
(about 30 s); later runs only re-download files whose listing timestamp changed.
`--offline` rebuilds from the cache without touching the network. `--source-dir DIR`
reads a local copy of the `/specs/` directory instead, e.g. on the openid.net host (see
[Deploying on openid.net](#deploying-on-openidnet)).

## How the data is derived

- **Spec and revision** come from the filename: `<name>-<version>-<rev>.html`,
  where `<rev>` is `NN` (draft), `IDn` (Implementer's Draft), `final`, or `erratan`.
  Older variants are also recognised (`-wd-NN`, dated `-YYYY-MM-DD`, `draft-…-NN`).
  The unversioned file (e.g. `openid-connect-core-1_0.html`) is the spec's canonical URL.
- **Title, date, editors and working group are read from the document**, never from
  the filename. Parsers cover xml2rfc v1, v2 and v3 output, pandoc, the greenbytes
  XSLT, and Word export. Editor initials in headers are expanded to full names from
  the Authors' Addresses section.
- **Revisions are ordered by the date in the document** (the directory listing date
  is used only when the document has none, and the UI marks it with †).
- **Status** is the most advanced stage reached: Final, Implementer's Draft or Draft.
  Only Implementer's Drafts and Finals have been approved by the Foundation membership;
  a Draft is a working group draft.
- **Latest approved** is the most recent approved document: the latest errata set
  of a Final, else the Final, else the latest Implementer's Draft.
- **Drafts after …** flags a spec with a draft dated after its latest approved
  document. The documents don't say what such a draft is for (errata, a revision or
  the next approval step), so the dashboard doesn't either. The headline counts only
  specs whose newer draft is from the last 12 months.
- A new version (e.g. 1.1 after 1.0) has its own filename, so it is a separate spec.
- **Renamed specs are one entry.** A spec published under several filenames (e.g.
  `fapi-2_0-baseline` → `fapi-2_0-security-profile` → `fapi-security-profile-2_0`) is merged
  into its newest name, with one continuous Draft → ID → Final history. Evidence: a
  "Renamed" redirect page on openid.net, an "Obsolete" redirect to a spec with the same
  title, or identical document titles. Renames with none of these are listed in the
  report for confirmation and merged with `renamed_to` in the overrides.
- **Obsolete** specs that were replaced by a different spec (Connect Messages → Core)
  stay separate, are hidden by default, and link to the successor.
- **Working group** comes from the document's Workgroup field, else its IANA
  "Change Controller" entry, else the WG mailing-list address it cites. These are
  normalised to current WG names (e.g. "Artifact Binding Working Group" → AB/Connect).
  When a document states none, the WG is inferred from related specs and marked `*`.

### Curated corrections

Some facts are not stated in the documents (for example, the WG of OpenID 2.0-era
specs). Put corrections in `crawler/overrides.json`:

```json
{
  "openid-simple-registration-extension-1_0": { "status": "final", "note": "Approved 2006" },
  "oauth-v2-form-post-response-mode-1_0": { "workgroup": "AB/Connect" }
}
```

Allowed fields: `title`, `workgroup`, `status`, `note`, `renamed_to` (merge a spec
renamed without a redirect page into its successor), `source_repo` (the file holding a
spec's working drafts, e.g. `{"repo": "modrna", "path": "openid-connect-user-questioning-api-1_0.xml"}`,
shown as a link to its history under github.com/openid; add one only after checking the
file is that spec), `obsolete` (`true`, or `{"by": "<successor key>", "note": "..."}`, for
a spec that openid.net has no redirect page for; it is then treated like the other
obsolete specs), and `moved_to` (work continued at
another body, e.g. `{"body": "IETF", "via": "draft-ietf-oauth-json-web-token", "rfc": 7519,
"rfc_title": "JSON Web Token (JWT)"}`). Moved specs are hidden with the obsolete ones by
default, show a "Moved to IETF" badge with the RFC link, and are left out of the sitemap. Keys can be a current or former name. Overridden fields are listed in
the detail panel so it is always clear what came from the document and what did not;
`source_repo` is a pointer rather than a correction, so it is not listed there.

### Descriptions

Each spec shows a short description under its name and identifier in the table, and
above the filename stem in the detail panel. It is also searched and exported to CSV
(with a `description_source` column). There are two sources:

- **Curated:** `crawler/descriptions.json`, spec key (current or former name) → plain
  text. It was imported from the one-line descriptions on
  <https://openid.net/developers/specs/> with

  ```bash
  python3 crawler/import_descriptions.py
  ```

  which adds entries for specs not yet in the file (`--update` also replaces changed ones)
  and lists the page items it could not use. The dashboard is meant to replace that page,
  so from then on the JSON file is the place to edit. An entry for a spec's current key
  wins over one for a former name; values must be at most 600 characters.
- **Abstract:** every other spec gets the Abstract of the document its title comes from
  (latest approved, else latest revision; failing that, the newest revision that has an
  Abstract). Sentences that appear in the Abstracts of three or more specs, such as
  "OpenID Connect 1.0 is a simple identity layer on top of the OAuth 2.0 protocol.", are
  dropped as context, as are sentences ending in a colon that introduce a list. Whole
  sentences are kept up to about 320 characters. The detail panel says which revision's
  Abstract it came from. To replace one, add an entry to `descriptions.json`.

## Source fixes report

Every crawl also writes `reports/source-fixes.md`
([latest](https://github.com/sakimura/openid-specs-dashboard/blob/reports/reports/source-fixes.md)): metadata
errors in the published documents themselves, for spec editors to fix at the source —
wrong or missing working group, inconsistent WG names, renames missing a redirect page,
probable author-name typos. An entry disappears once a corrected revision is published;
the matching override can then be removed. The report reflects the documents before any
override is applied.

## Design

Colors, type and components follow the OpenID Foundation design system
(`OIDF_Slide_Design_System.md`, 1 Nov 2026): one orange hue plus warm neutrals, light only,
Arial. Orange is never used for text on white. In charts and chips, orange means a spec has
reached Final; greys mean it has not. The OpenID logo (`public/img/openid-logo.webp`) sits
top left and links to openid.net. The slide design system places it top right; on a web page
top left follows the usual site convention.

## Hosting on GitHub Pages (current prototype)

`.github/workflows/pages.yml` runs the parser tests and the crawler daily (03:17 UTC),
on every push to `main`, and on demand (Actions → Run workflow). It then deploys
`public/` to GitHub Pages. When the source-fixes report changes, the workflow commits
it to the `reports` branch, which holds only the report, so that branch's history shows
what has been fixed. `public/data/` and `reports/` are generated and not committed on
`main`; run the crawler before previewing locally.

`main` is protected by the "Protect main" ruleset (active since 2 Nov 2026):
- changes arrive only through pull requests (no approval is required, so a maintainer
  can merge their own);
- the `build` check (tests and a trial crawl), reported by GitHub Actions, must pass
  before merging;
- force pushes and deleting the branch are blocked;
- nobody can bypass these rules, repository admins included.

## Sitemap for search engines

Every crawl also writes `public/sitemap-specs.xml`: one URL per live spec, the page a
search engine should send people to. That is the spec's unversioned URL (e.g.
`openid-connect-core-1_0.html`), which openid.net points at the latest approved document,
or at the latest draft when nothing has been approved. A spec without an unversioned URL
gets its latest approved document, else its latest draft. Numbered drafts, superseded
Implementer's Drafts and obsolete specs are left out. So are abandoned drafts: never
approved, only published as numbered drafts and last revised before 2012, such as the
2011 `draft-jones-*` IETF drafts (since published as RFCs) and the 2006 OpenID 2.0-era
drafts. They stay on the dashboard. `<lastmod>` is the date the file last
changed in the directory listing.

The current `https://openid.net/addl-sitemap.xml` lists only the `/specs` directory and the
specs page, so crawlers see all ~2,600 files as equals. To use this one:

1. Serve it from openid.net, e.g. as `https://openid.net/specs/sitemap-specs.xml`. A sitemap
   may only list URLs on its own host and under its own path, unless that host's
   `robots.txt` points to it. Served with the dashboard at
   `/developers/specs/sitemap-specs.xml`, it needs the `robots.txt` line.
2. Add `Sitemap: https://openid.net/specs/sitemap-specs.xml` to `robots.txt`, or submit it
   in Google Search Console and Bing Webmaster Tools.

A sitemap says what to crawl, not which page to prefer. To stop numbered revisions from
competing with the approved text, openid.net would also send
`Link: <https://openid.net/specs/…-1_0.html>; rel="canonical"` on each numbered revision.
That is a server setting; the published documents stay unchanged.

## Security

The crawler and the page treat everything from openid.net/specs as untrusted input.

- **Crawler:** filenames must be plain basenames (`[A-Za-z0-9][A-Za-z0-9._-]*`, which every
  real spec filename matches); anything else is skipped. Cache writes are confined to the
  cache directory and never follow symlinks. Fetches go only to `https://openid.net`,
  including redirects. Limits: 8 MB for the listing, 16 MB per document, 20,000 listing
  entries, and 5,000 downloads or 1 GB per run. Cache files are written through new
  temporary files and read without following symlinks.
- **The crawl fails, and writes nothing, when** more than 5% of downloads fail, fewer
  than 50 specs come out, or specs or revisions drop by more than 10% since the last good
  build (`.cache/specs/.last-good.json`), or more of that build's spec names or revision
  files disappear than 2% of them or 3, whichever is larger. The floor of 3 lets a small
  set lose one or two items (a withdrawn draft) without failing. A failed run deploys nothing, so the last good
  site stays up.
- **Page:** `specs.json` is checked on load. Only known fields are copied into fresh
  objects. File names, formats, dates, statuses and severities must match expected values,
  or the item is dropped, as is a spec with no usable revision. Values from the documents
  (such as WG names) are never used as object keys. Text is HTML-escaped, and URL parts
  are percent-encoded. URL-hash parameters are checked against allowed values.
- **CSV export:** a cell that starts with `= + - @`, their full-width forms, whitespace or a
  control character gets a leading `'`, and line breaks become spaces. In LibreOffice no
  such cell imports as a formula, and none did in Excel for Mac either, including after
  saving and reopening (see `tests/verify/README.md`). The `'` shows in the cell; that is
  the price of keeping the cell inert. The file starts with a UTF-8 BOM so that Excel reads
  non-ASCII text correctly.
  A Content-Security-Policy meta tag allows only same-origin scripts, styles and data.
  `frame-ancestors` needs an HTTP header, which GitHub Pages cannot set; add it on openid.net.
- **CI:** the workflow is read-only by default. The crawl job cannot push or deploy, the
  `report` job only commits the Markdown report, and only `deploy` can publish Pages.
  Actions are pinned to commit SHAs. Pull requests run the tests and a trial crawl,
  but deploy nothing.

## Deploying on openid.net

The dashboard is meant to replace `https://openid.net/developers/specs/`, which today is
a WordPress page served by Apache behind a CDN. Requests for that path have to reach the
static files in `public/` instead of WordPress. All asset paths are relative, so any
directory works as long as the URL ends in `/`.

**With access to the virtual host (preferred).** Check the repository out outside the web
root, e.g. at `/srv/openid-specs-dashboard`, and map the path to its `public/`:

```apache
Alias /developers/specs /srv/openid-specs-dashboard/public

<Directory /srv/openid-specs-dashboard/public>
    Require all granted
    Options -Indexes
    AllowOverride None
    DirectoryIndex index.html

    <IfModule mod_headers.c>
        Header always set Content-Security-Policy "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
        Header always set X-Content-Type-Options "nosniff"
        Header always set Referrer-Policy "strict-origin-when-cross-origin"
        <FilesMatch "\.(html|js|css|json|xml)$">
            Header set Cache-Control "public, max-age=600"
        </FilesMatch>
    </IfModule>
</Directory>
```

- `mod_dir` redirects `/developers/specs` to `/developers/specs/`.
- The directory is outside the web root, so WordPress's `.htaccess` does not apply. If the
  WordPress rewrite rules are in the virtual host instead, they run before `Alias`; put
  `RewriteRule ^/developers/specs(/.*)?$ - [L]` ahead of them.
- The header repeats the meta tag's policy and adds `frame-ancestors`, which only works
  as a header.

**With `.htaccess` only.** Copy the contents of `public/` into
`<web root>/developers/specs/`. WordPress's standard rules leave existing files and
directories alone. Put this `.htaccess` in that directory; it needs `AllowOverride` to
allow `Options` and `FileInfo`:

```apache
DirectoryIndex index.html
Options -Indexes
<IfModule mod_headers.c>
    Header always set Content-Security-Policy "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    Header always set X-Content-Type-Options "nosniff"
    <FilesMatch "\.(html|js|css|json|xml)$">
        Header set Cache-Control "public, max-age=600"
    </FilesMatch>
</IfModule>
```

Check that WordPress deployments and backup restores leave the directory in place.

**Either way:**

1. Run the crawler daily from cron, as a user that can write only to the dashboard's
   files and read `/specs/`. On the openid.net host it can read the directory from disk
   instead of over HTTPS:
   `cd /srv/openid-specs-dashboard && python3 crawler/build_data.py --source-dir <web root>/specs`
   updates `public/data/specs.json` and the sitemap. With the `.htaccess` setup, add
   `--out <web root>/developers/specs/data/specs.json` and
   `--sitemap <web root>/developers/specs/sitemap-specs.xml`. Files are replaced whole,
   so a request never reads a half-written one. See below for how the two ways of reading
   `/specs/` compare.
2. Set the WordPress page back to draft rather than deleting it, so the change can be undone.
3. Purge `/developers/specs/*` from the CDN after switching; it caches pages for an hour.
4. If the sitemap is served from the dashboard's directory, add
   `Sitemap: https://openid.net/developers/specs/sitemap-specs.xml` to `robots.txt` (see
   [Sitemap for search engines](#sitemap-for-search-engines)).
5. Check the result:

   ```bash
   curl -sI https://openid.net/developers/specs | grep -i location
   curl -sI https://openid.net/developers/specs/ | grep -i -E 'content-security|cache-control'
   curl -s https://openid.net/developers/specs/data/specs.json | head -c 200
   ```

### Reading `/specs/` from disk

`--source-dir` builds the same data as the HTTPS crawl, from the files themselves:

- The listing comes from the directory: regular files only, without hidden files or
  subdirectories, with the modification time in local time to the minute, as Apache's
  index shows it. Run cron in the web server's time zone, or dates near midnight shift.
- Symlinks are followed, as Apache follows them, but only to files inside the directory.
  Anything else is skipped with a warning.
- Documents are read in place, so nothing is downloaded or cached. The same checks
  apply: filename allowlist, 16 MB per document, and the comparison with the last good
  build in `.cache/specs/.last-good.json`.
- `.htaccess` rules in `/specs/` are not seen. The dashboard reads redirect stubs from
  the documents, so they are unaffected.

GitHub Actions keeps crawling over HTTPS, so GitHub Pages stays up to date. Before
switching, compare the two on the host; only `generated` should differ:

```bash
python3 crawler/build_data.py --out /tmp/https.json --report /tmp/https.md --sitemap /tmp/https.xml
python3 crawler/build_data.py --source-dir <web root>/specs --out /tmp/disk.json --report /tmp/disk.md --sitemap /tmp/disk.xml
python3 -c 'import json,sys; a,b=(json.load(open(p)) for p in sys.argv[1:]); a.pop("generated"); b.pop("generated"); print("same" if a == b else "different")' /tmp/https.json /tmp/disk.json
```

A copy of the cached HTTPS crawl laid out as a directory, with the listing's
modification times, gave identical `specs.json`, report and sitemap.

## Tests

```bash
python3 -m unittest discover -s crawler
```

```bash
node --test tests/*.test.mjs
```

The second runs `public/app.js` under Node against hostile data: prototype keys,
bad statuses, unsafe file names and URLs, malformed records and CSV formula cells.
