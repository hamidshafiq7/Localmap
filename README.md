# Wah Cantt Offline Maps (DSA project in Python)

Offline street map of Wah Cantt with search, route finding and location sharing,
built from OpenStreetMap data.

## Publish on GitHub Pages
1. Create a repository and upload everything in this folder (including `.github`).
2. **Settings → Pages → Source: GitHub Actions**.
3. **Actions → Build map and publish → Run workflow**.

The workflow runs the tests, downloads current Wah Cantt data, embeds it in
`index.html` and publishes the site.

## Run locally (Python 3.9+, no packages needed)
    python build.py --fetch      # download map data and build index.html
    python cli.py search hospital
    python cli.py route "33.77,72.75" "33.75,72.73" --mode walk
    python -m unittest discover -s tests

Without the fetch step, `index.html` offers to download the map in the browser.
**Save offline copy** then produces a single HTML file with the map inside.

## Data structures and algorithms
| Item | Used for | Cost | Python file |
|---|---|---|---|
| Adjacency-list graph | road network | O(V+E) space | algorithms.py |
| Binary min-heap | priority queue | O(log n) | structures.py |
| Dijkstra | shortest route | O((V+E) log V) | algorithms.py |
| A* (haversine heuristic) | faster shortest route | same worst case | algorithms.py |
| BFS / DFS | comparison (ignore road length) | O(V+E) | algorithms.py |
| Trie | autocomplete | O(prefix + matches) | structures.py |
| KD-tree | nearest road and place | O(log n) average | structures.py |
| Union-Find | largest connected network | near O(1) per op | structures.py |
| Nearest neighbour + 2-opt | multi-stop ordering (heuristic) | O(n^3) per pass | algorithms.py |

The website cannot run Python, so `web/template.html` contains a JavaScript port
of the same algorithms. The tests check that both return identical routes.
Edit the template, not `index.html`, then run `python build.py`.

## Limits
- This is not Google Maps: no live traffic, Street View, photos, ratings or reviews.
  Detail depends on what volunteers have mapped in OpenStreetMap.
- Multi-stop ordering uses straight-line distance.
- Turn restrictions are not applied. Check signs and cantonment access rules.
- Sharing sends a fixed position, not a continuously updating one.
- Location needs HTTPS (GitHub Pages provides it).

Map data © OpenStreetMap contributors, available under the ODbL.
