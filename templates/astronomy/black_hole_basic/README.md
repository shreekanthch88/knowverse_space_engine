# Black Hole Basic Visualisation (Illustrative) — `astronomy/black_hole_basic` v1.0.0

Starter scientific template for **KNOWVERSE SCIENCE ENGINE** Phase 3.

> **Important:** This template emits **declarative scene configuration data only**. It does not invoke Blender, render images, or produce video (rendering arrives in Phase 4).

## Scientific Classification
- **Representation Level:** `approximate_simulation` (with stylized visual aids)
- **Model Basis:** Non-rotating, uncharged Schwarzschild metric reference formulas.

## Reference Equations & Units
- Schwarzschild radius:
  $$r_s = \frac{2 G M}{c^2}$$
  computed using nominal $GM_{\odot} \approx 1.3271244 \times 10^{20}\ \text{m}^3\,\text{s}^{-2}$ and $c = 299{,}792{,}458\ \text{m}\,\text{s}^{-1}$.
- Gravitational radius: $r_g = r_s / 2$.
- Innermost stable circular orbit (ISCO): $r_{\text{ISCO}} = 3 r_s = 6 r_g$.

For the default $M = 10\,M_{\odot}$, $r_s \approx 29.53\ \text{km}$ and $r_{\text{ISCO}} \approx 88.60\ \text{km}$.

## Parameters

| Name | Type | Default | Range / Choices | Unit |
|---|---|---|---|---|
| `mass_solar` | `float` | `10.0` | `3.0` – `1000.0` | `solar_masses` |
| `accretion_disk_radius_rg` | `float` | `12.0` | `4.0` – `40.0` | `gravitational_radii` |
| `disk_glow_intensity` | `float` | `1.2` | `0.1` – `5.0` | `normalized` |
| `show_spacetime_grid` | `boolean` | `true` | `true` / `false` | — |
| `show_lensing_ring` | `boolean` | `true` | `true` / `false` | — |
| `orbiting_body_enabled` | `boolean` | `true` | `true` / `false` | — |
| `camera_preset` | `enum` | `orbit_reveal` | `orbit_reveal`, `equatorial_glide`, `polar_overview` | — |
| `accent_color` | `color_hex` | `#FF9A3C` | 6-digit hex | — |

## Assumptions & Limitations
- Not a full GRMHD simulation or relativistic ray-traced renderer.
- Does not model black-hole spin (Kerr metric), relativistic Doppler beaming, or radiative transfer.
- Curved space-time grid is an embedding analogy for educational clarity.
- Marked `reviewed: false` pending scientific review.

## Licensing
- Authored internally for KNOWVERSE SCIENCE ENGINE; no external third-party media assets bundled.
- Overall repository license remains TBD; `commercial_use_allowed` is set to `false` until finalized.
