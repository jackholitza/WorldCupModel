# World Cup Forecasts

[Explore the 2026 forecast exhibit](https://jackholitza.github.io/WorldCupModel/)

A June 10, 2026 snapshot of Jack Holitza’s tournament model. Browse 72 group-stage forecasts and compare expected points for 48 teams. All groups and probabilities are present in the HTML, including when JavaScript is disabled.

## Where the numbers come from

The exhibit uses the probabilities in [fixture_model_baselines.json](WCLIVE/cache/derived/fixture_model_baselines.json). The fixture master verifies team order and group membership. Its separate odds fields belong to a different set of estimates. Historical result overlays are excluded from the exhibit.

Expected points are the sum of three times the win probability plus the draw probability over each team’s matches. Calculations use the stored precision. Display percentages are rounded together to total 100.0%.

## Rebuild

Run `python3 exhibit/build.py` from the repository root, then open `index.html`. The builder checks the team roster, fixture identities, group pairings and probability totals before writing the exhibit. GitHub Pages serves the static files directly.

The original application bundle, model caches and matchday integration remain in the repository for reference.
