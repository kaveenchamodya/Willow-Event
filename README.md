# Willow Upcoming Matches JSON

This repository automatically updates `upcoming_matches.json` with the upcoming match cards
shown on the public Prime Video Willow TV Canada storefront. It also refreshes JPEG thumbnails
under `thumbnails/`.

## What the JSON contains

- `updated_at`: UTC timestamp of the last successful update
- `count`: number of upcoming matches
- `matches[]`: match ID, title, status, schedule text, match URL, thumbnail URL, and repository image path

## Setup

1. Create a GitHub repository and upload all files in this folder, including `.github/workflows/update.yml`.
2. In the repository, open **Actions** and enable workflows if prompted.
3. Open **Update Willow upcoming matches JSON** and choose **Run workflow** to test.
4. The scheduled workflow then runs every 6 hours (UTC).

## JSON URL

After the first successful run, the JSON can be read from:

`https://raw.githubusercontent.com/OWNER/REPOSITORY/BRANCH/upcoming_matches.json`

Replace `OWNER`, `REPOSITORY`, and `BRANCH` with your GitHub username, repository, and branch
(usually `main`). If GitHub Pages is enabled, you can also publish the JSON there.

## Notes

- The HAR supplied for this project showed the page's `UPCOMING` cards in the HTML and JPEG
  image URLs in each card's `<picture>` element. This script parses those elements directly.
- The workflow does not use HAR cookies, login tokens, or other captured browser credentials.
- This depends on the public page being accessible to GitHub-hosted runners. Prime Video may
  change markup or restrict automated requests; if so, inspect the Actions log.
- Respect Prime Video's terms and image copyright. The JSON stores the source image URLs as well
  as local copies in the repository.
