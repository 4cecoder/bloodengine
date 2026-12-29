# Rio sky and weather

Run `blood run --release weather_demo.main` for a local day, seven daily totals and a vertical slice through a mature cell.
Both packages take fractional UTC days from `be.sky.utc(2000, 1, 1, 0.0)`. East is +X, up +Y, south +Z, in metres.
Weather uses UTC−3 year round. The coast runs along z=0 and the synthetic ridge along z=−4200.

## Sky

`at(t, Site {})` defaults to −22.9°, −43.3° (east positive). Directions are geometric unit vectors.
Phase runs from new (0) through full (0.5). Lit is the visible disc fraction.
`crossings` gives optional UTC hours. For the Sun use −0.833°, for the Moon −0.83° after parallax,
and for twilight −6°, −12° or −18°. The ten-minute search can miss grazing pairs near the poles.

[USNO solar coordinates](https://aa.usno.navy.mil/faq/sun_approx) and Meeus, *Astronomical Algorithms*, ch. 12–13, 21 and 47,
with linear precession and truncated lunar series. Cache `catalogue()` once and call `direction` for each of
[300 J2000 stars](../../licenses/BSC5P.txt). Intended for modern dates. No proper motion, nutation, terrain horizon or variable refraction.

* [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) observer coord@399, sea level, airless quantities 4 and 10,
  2025-01-01 12 UTC. Angular errors were 0.003° Sun and 0.029° Moon. Lunar illumination was within 0.3 percentage points.
* [USNO](https://aa.usno.navy.mil/api/rstt/oneday?date=2025-01-01&coords=-22.9,-43.3&tz=0)
  on Jan 1, Mar 20 and Jun 21 2025. Largest absolute difference across 18 rises, sets and civil twilight events was 0.63 min
  against minute-rounded times. These samples give no all-date bound.

## Weather

`sample(seed,t,x,z)` gives °C, relative humidity, cloud and haze fractions, wind and gust in m/s and rain in mm/h.
Daily hash draws drive interpolated anomalies, frontal passages and rain bands. `wetness` replays 12 hours of
five-minute rain and drying into a 2 mm film. All other queries use direct evaluation.

The climate test samples (0,0) every ten minutes over 1991–2020 with seed 42. Against the
[INMET Saúde table](https://en.wikipedia.org/wiki/Rio_de_Janeiro#Climate) (1981–2010 temperature, 1961–90 rain and humidity),
annual rain was 1053.0 vs 1069.4 mm. Maximum monthly errors were 13.8 mm and 0.66°C. Monthly mean humidity was
78.3–78.9% vs 77–80%. These are calibration targets. Wind, extremes and individual events remain unvalidated.

| Evidence | Game rule |
|---|---|
| [Climatologia da precipitação no município do Rio de Janeiro](https://www.scielo.br/scielo.php?pid=S0102-77862009000100003&script=sci_arttext) and [On the Kinematics of Sea-Land Breeze](https://www.scielo.br/j/aigeo/a/HrZVpQmF5FsnyTHMdNwzQmK/?lang=en) | Afternoon onshore flow reverses overnight. Heat and moisture favour one 14–18h ridge initiation, especially in summer. |
| [NOAA Life Cycle of a Thunderstorm](https://www.noaa.gov/jetstream/thunderstorms/life-cycle-of-thunderstorm) | Growing updraft, spreading cool gust, mature rain core, weakening downdraft, residual anvil. The cell moves coastward with crosswind drift. |
| [Relationships between lightning flash rates and radar reflectivity](https://doi.org/10.1029/2011JD017123) | Mixed-phase updraft volume is proxied by squared maturity. Filter the local day's ordered `strikes` by UTC interval. Strength is relative. Add `delay(x,z)` seconds at 343 m/s. |

Timings, tracks, radii, probabilities and intensities are game parameters. No resolved terrain, cell mergers, flooding or lightning channel physics.

## Clouds and future drawing

Prepare `clouds(seed,t)` once. Each layer has bounds, cover control, drift and peak condensate.
`density(x,y,z)` sums g/m³. [Lawrence (2005)](https://doi.org/10.1175/BAMS-86-2-225) motivates
125(T−Td) metres above ground with Magnus dew point. [Parcel ascent and entrainment](https://maths.ucd.ie/met/msc/fezzik/Synop-Met/Ch06-2-3-Slides.pdf)
motivate increasing water above base and dilution at edges. Heated land and ridge lift favour cumulus.
Near saturation gives stratus, cooling over a model sea gives [fog](https://www.weather.gov/safety/fog-advection),
and a high veil precedes fronts. [Schneider’s Nubis](https://www.guerrilla-games.com/read/nubis-authoring-real-time-volumetric-cloudscapes-with-the-decima-engine)
informs the advected coverage and height masks. Lobes repeat. Ice and liquid share one empirical profile model.

* For visible light use [droplet extinction](https://reef.atmos.colostate.edu/~odell/AT622/stephens_notes/AT622_section14.pdf)
  σt = 3L/(2ρw re), L in kg/m³, ρw = 1000 kg/m³ and effective radius re in metres. Use σs = ωσt,
  σa = (1−ω)σt and T = exp(−∫σt ds). Ice needs separate optics.
* [Hillaire 2020, A Scalable and Production Ready Sky and Atmosphere Rendering Technique](https://doi.org/10.1111/cgf.14050)
  suggests transmittance and multiple-scattering tables, sky view and aerial perspective. Add molecular and aerosol
  extinction to cloud extinction. Use Rayleigh phase 3(1+μ²)/(16π) and cloud HG(g,μ) = (1−g²)/(4π(1+g²−2gμ)^(3/2)).
* For cloud sunlight approximate the source by σs E Σ bⁱ exp(−aⁱ τsun) HG(cⁱg,μ), i=0..3, with a,b,c in (0,1).
  This is the contrast approximation discussed by [Wrenninge, Art-Directable Multiple Volumetric Scattering](https://history.siggraph.org/wp-content/uploads/2022/10/2015-Talks-Wrenninge_Art-Directable-Multiple-Volumetric-Scattering.pdf)
  and [Hillaire, Physically Based Sky, Atmosphere and Cloud Rendering in Frostbite](https://media.contentapi.ea.com/content/dam/eacom/frostbite/files/s2016-pbs-frostbite-sky-clouds-new.pdf).
  Weight each constant-source step by Tview (1−exp(−σt Δs))/σt. No renderer or GPU timing yet.

## Drawn

`engine/render/air.blood` draws it: scattering and ozone through the air, two layers of cloud marched through noise, and high wisps, into a map of the whole sky.
A sixteenth of the map is redrawn each frame, so clouds and light move without a hitch. Fog takes its colour from the same map. `apps/town/day.blood` joins the sky, the weather and the
light to the town's clock. Clouds shade the land (`Air.shade`). Missing: stars and the moon's phase on the card, and rain.
