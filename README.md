# vsubacius.github.io

My portfolio site, live at [vsubacius.github.io](https://vsubacius.github.io/). Plain HTML, CSS and JavaScript with no build step.

| Path | What it is |
| --- | --- |
| `index.html`, `assets/` | Home page. The hero chart plays `assets/sortie.json`, a recorded run from the UAV swarm simulator |
| `uav-swarm/` | 3D system model of the UAV relay swarm |
| `uav-swarm/replay/` | 3D replay of recorded runs, learned policy next to a fixed rule |
| `sniff/` | 3D assembly of SNIFF, our senior design electronic nose |

To run it locally:

```bash
python3 -m http.server 8000   # then open http://localhost:8000
```

The typeface is [B612](https://github.com/polarsys/b612), under the SIL Open Font License (`assets/fonts/B612-LICENSE.txt`).
