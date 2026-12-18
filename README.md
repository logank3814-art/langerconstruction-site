# langerconstruction-site

Website for Langer Construction, Jupiter, Florida. One page: `index.html`, photos in `img/`, video in `vid/`.

Before launch: delete the `noindex` line near the top of `index.html`. The custom domain is set in `CNAME`.

The "Latest on Instagram" section refreshes itself every hour from @langerconstruction (`update_instagram.py`, run by `.github/workflows/update.yml`). To refresh it now: Actions tab, "Update Instagram", "Run workflow".
