name: Save pictures into the site

on:
  workflow_dispatch:

permissions:
  contents: write

jobs:
  images:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Download the pictures
        run: python3 get_images.py

      - name: Commit the images folder
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add images
          if git diff --cached --quiet; then
            echo "No new pictures to save."
          else
            git commit -m "Save pictures into the site"
            git push
          fi
