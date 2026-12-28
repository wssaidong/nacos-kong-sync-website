# Film script — nacos-kong-sync launch film (38.4 s, 1080p60)

Dark tech style, Kong blue + Nacos green. One copy plane at y=218 across the film.
Cut grid: 100 BPM beat grid from the score (beat 0 = source 0.1125 s).

| Act | Frames | Shot | On-screen line (readable → until) |
| --- | --- | --- | --- |
| 1 pain | 0–439 | Kong targets vs live service | "Your instances just changed." (30–170) / "Your Kong targets didn't." (190–330) |
| 2 turn | 439–727 | terminal types docker run | "One container keeps them in sync." (462–660) |
| 2 flow | 727–1297 | Nacos → pipe → Kong, weights | "Instances become targets. Live." (900–1040) / "Weights track every change." (1090–1236) |
| 3 proof | 1297–1585 | real console topology view | "The whole mapping, at a glance." (1330–1520) |
| 3 proof | 1585–1879 | real Grafana dashboard | "Drift turns red. P95 stays in view." (1615–1790) |
| 4 CTA | 1879–2304 | benefit → mark → repo/npx/site | "Stop babysitting Kong targets." (1910–2050) |

Real-footage attribution chips are burned into the act-3 shots
("console - topology view", "grafana - bundled dashboard - 34 panels").

## Truthful-claim notes

- Since v0.6.0 the product ships an outbound alert webhook (notifications V9,
  upstream issue #29). The film itself makes no alerting claim either way —
  it only shows console + Grafana surfacing, no phone-push shot.
- Weights (100 → 0 amber drain → 100) mirror the real drain behavior
  (drain_sec zero-weighting before removal).
- docker run command matches the site quickstart exactly (image tag 0.9.0,
  site-wide v0.9.0 sync).
