# Links into the desktop app (`/open/<route>/`)

`https://blowhorn.ai/open/<route>/` is a normal web link that opens the
Blowhorn desktop app on one screen, for support replies, docs and email,
where a `blowhorn://` link is not clickable. Example:
`https://blowhorn.ai/open/debug/support/` opens the Debug area at the Support
card.

## How it works

- `data/app_links.json` lists every route, with what it opens
  (`schemas/app_links.schema.json`, checked by `make check-schemas`).
- `content/en/open/_content.gotmpl` builds one page per route;
  `content/en/open/_index.md` is `/open/` itself (`blowhorn://open`, raise the
  console). Every page uses `layouts/open.html`, is `noindex` and is left out
  of the sitemap.
- `assets/js/open-app.js` hands the page's own Open link to the browser once.
  If the page is still in front two seconds later (no blur, not hidden), the
  app did not open, and the page says so. Without JavaScript, the Open button
  and the Download link are on the page all along.

## Rules

- **The list is closed.** GitHub Pages serves only the pages the build wrote,
  and the target is read from the data file, never from the address, so the
  site forwards no route it was not built with. An unknown `/open/...` path is
  the site's 404.
- **Navigation only.** A route is listed only when the desktop app treats it
  as navigation: `parseAppLink` in the product repository's
  `desktop/src/shared/setup-links.ts`. Never list a route that signs in, runs
  setup, sends or saves (`signin`, `signup`, `onboarding`, `content/new`), or
  a detail route that carries an id.
- **Add a route** when the app ships it: one entry in `data/app_links.json`,
  and the product's "Links into the app" table in
  `docs/reference/use-the-desktop-app.md` lists the same route.
