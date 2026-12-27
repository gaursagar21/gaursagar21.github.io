"""The film, shot by shot: where the camera is, what the light and weather are at each moment. This is the file to play with.

Feet. x grows to the east (the road), z to the south, y is up. The house is x -41..3, z -31..13; the lane is z -42..-31; the gate is near x -22.
A shot:  t0, t1   when it starts and ends, in seconds
         scene    'day' (gate open) or 'night' (gate shut, diyas and strings of lights)
         cam      [(how far through the shot 0-1, camera x y z, point it looks at x y z, view angle), ...]
         look     the light: daylight(sun's compass bearing, sun's height), indoors(..., lamps, exposure), monsoon(), dusk(), night(); expo = exposure
Change a shot and run again: only the changed parts are drawn again."""
import numpy as np
K = ['t', ('e', 3), ('a', 3), 'fov', 'saz', 'sel', 'sunI', ('sunC', 3), ('w', 24), ('zen', 3), ('hor', 3), ('glow', 3), 'cloud', 'cx', 'star', 'expo', 'wet', 'fogD', ('fogC', 3), 'rain', 'lamp', 'str', 'bloom', 'frame', 'passes', 'fw', 'fade', 'warm']
DEF = dict(t=0, e=[0, 0, 0], a=[0, 0, 1], fov=50, saz=78, sel=32, sunI=0, sunC=[1, 1, 1], w=[0] * 24, zen=[.3, .5, .85], hor=[.75, .82, .9], glow=[1, .8, .5], cloud=0, cx=0, star=0, expo=1, wet=0, fogD=0, fogC=[.7, .75, .8], rain=0, lamp=0, str=0, bloom=.5, frame=0, passes=4, fw=0, fade=1, warm=0)
SUNS = [(68, 9), (78, 32), (90, 60), (282, 27), (290, 9)]
def line(**k):
    d = {**DEF, **k}; o = []
    for q in K:
        if isinstance(q, tuple): v = np.ravel(d[q[0]]); assert len(v) == q[1], q; o += [float(x) for x in v]
        else: o.append(float(d[q]))
    return ' '.join('%.6g' % x for x in o) + '\n'
def weights(sky, bounce, lamps, fire):      # colours of: the sky, each of the five suns' bounces, lamps, flames
    return list(sky) + [x for b in bounce for x in b] + list(lamps) + list(fire)
def sunstate(az, el):                        # sun colour and strength for its height, and which baked bounces stand for it
    k = np.clip(el / 40, 0, 1); col = np.array([1, .52 + .42 * k ** .6, .24 + .62 * k ** .7]); I = 3.4 * np.clip(el / 14, 0, 1) ** .7 * (0.65 + 0.35 * k)
    d = lambda a, e: np.array([np.cos(np.radians(e)) * np.sin(np.radians(a)), np.sin(np.radians(e)), -np.cos(np.radians(e)) * np.cos(np.radians(a))]); s = d(az, el); c = np.array([max(1e-3, s @ d(*q)) ** 60 for q in SUNS]); c /= c.sum(); return col, I, c
from scipy.interpolate import CubicSpline
FPS = 24; X = 0.7                                             # crossfade, s
ease = lambda x: (lambda x: x * x * (3 - 2 * x))(np.clip(x, 0, 1)); A = np.array
def path(keys):                                               # [(t 0-1, eye, aim, fov)] -> smooth, at rest at both ends
    t = A([k[0] for k in keys], float); v = A([[*k[1], *k[2], k[3]] for k in keys], float); c = CubicSpline(t, v, bc_type='clamped') if len(keys) > 2 else None
    return lambda u: c(u) if c else v[0] + (v[1] - v[0]) * u
def L(a, b, t): return A(a, float) * (1 - t) + A(b, float) * t
def daylight(az, el, cloud=.3, **k):
    col, I, c = sunstate(az, el); b = float(np.clip(el / 32, 0, 1)); zen = L([.14, .21, .44], [.15, .34, .78], b); hor = L([1.05, .70, .50], [.68, .79, .92], b ** .7); skyc = L([.40, .41, .52], (zen * .5 + hor * .5) * 1.2, b ** .8)
    d = dict(saz=az, sel=el, sunI=I, sunC=col, zen=zen * (.75 + .45 * b), hor=hor * (.8 + .35 * b), glow=col * [1, .8, .55] * (1.15 - .55 * b), w=weights(skyc, [col * I * x for x in c], [.03, .03, .03], [0] * 3), cloud=cloud, fogD=1300 + 400 * b, fogC=(hor * .62 + zen * .38) * (.95 + .05 * b), expo=.95 - .22 * b, warm=.6 * (1 - b), bloom=.45); d.update(k); return d
def indoors(az, el, lamps, expo, day=3.0, **k):
    d = daylight(az, el, **k); w = d['w']; w[18:21] = list(A([.82, .92, 1.27]) * lamps); w[0:3] = list(A(w[0:3]) * day); d.update(expo=expo, lamp=.8, fogD=0, bloom=.3); return d
def monsoon(k=1.0, **q):
    zen = A([.21, .25, .30]); hor = A([.40, .45, .50]); d = dict(saz=70, sel=40, sunI=0, zen=zen, hor=hor, glow=[0, 0, 0], w=weights([.36, .42, .49], [[0] * 3] * 5, A([1.0, .80, .56]) * .40, [0] * 3), cloud=.95, fogD=260, fogC=hor * .92, expo=1.35, wet=1, rain=k, lamp=1.4, bloom=.6, warm=-.4); d.update(q); return d
def night(k=1.0, **q):
    d = dict(saz=250, sel=-9, sunI=0, zen=[.010, .016, .040], hor=[.045, .040, .060], glow=[0, 0, 0], w=weights([.022, .028, .055], [[0] * 3] * 5, A([1.0, .80, .58]) * .27 * k, A([1.0, .70, .42]) * .33 * k), cloud=.12, star=.5, expo=2.35, fogD=900, fogC=[.04, .036, .05], lamp=1.1 * k, str=k, bloom=.95, warm=.35, fw=1); d.update(q); return d
def blend(a, b, k):                                           # one light into another (the eye getting used to indoors)
    o = dict(a)
    for q in ('expo', 'w', 'lamp', 'bloom'): o[q] = np.array(a.get(q, DEF[q]), float) * (1 - k) + np.array(b.get(q, DEF[q]), float) * k
    return o
dusk = lambda u: {**daylight(258, 8 - 6.5 * u, .55, cx=2, warm=1.0, expo=1.15 + .35 * u, hor=A([1.0, .55, .30]) * (1.0 - .35 * u), zen=A([.20, .26, .52]) * (.95 - .45 * u), fogD=2200, fogC=A([.70, .54, .56]) * (.85 - .45 * u), lamp=.5 + .7 * u, bloom=.6),
    'w': weights(A([.44, .46, .62]) * (1.0 - .5 * u), [[0] * 3] * 3 + [[.10, .06, .03]] + [[.5 - .35 * u, .26 - .18 * u, .12 - .08 * u]], A([1.0, .80, .58]) * (.10 + .26 * u), [0] * 3)}
SHOTS = [
  dict(name='dawn', t0=0, t1=10, scene='day', cam=path([(0, (33, 40, -94), (-12, 21.0, -14), 46), (.55, (20, 18, -66), (-11, 14.0, -18), 50), (1, (13, 6.4, -50), (-10, 12.4, -19.5), 56)]),
       look=lambda u, t: daylight(60 + 8 * ease(u), 5 + 15 * ease(u), .36, cx=.012 * t * 3, star=0, expo=1.18 - .18 * u)),
  dict(name='gate', t0=10, t1=26, scene='day', cam=path([(0, (2.2, 5.7, -38.4), (-13, 8.6, -27), 60), (.24, (-9, 5.7, -38.2), (-19.5, 8.2, -26), 62), (.42, (-19.8, 6.0, -37.2), (-22.6, 7.6, -24), 62), (.60, (-22.0, 7.2, -27.0), (-25.6, 7.2, -15), 66), (.77, (-26.2, 7.2, -21.0), (-32.6, 6.6, -9.2), 68), (.90, (-28.8, 7.1, -18.3), (-35.4, 6.1, -7.2), 67), (1, (-30.6, 7.0, -16.6), (-37.9, 5.7, -6.6), 66)]),
       look=lambda u, t: blend(daylight(60, 24, .3, expo=1.12, cx=.3 + .015 * t), indoors(60, 24, .22, 1.5, cx=.3 + .015 * t), ease((u - .40) / .20))),
  dict(name='first', t0=26, t1=34, scene='day', cam=path([(0, (-15.2, 20.0, -3.6), (-25.7, 18.5, -17.2), 63), (.52, (-17.6, 20.0, -5.4), (-29.0, 18.7, -13.5), 63), (1, (-20.6, 20.0, -7.0), (-34.0, 19.6, -6.0), 66)]),
       look=lambda u, t: indoors(100 + 60 * u, 45, .20, 1.55, cloud=.25)),
  dict(name='rain1', t0=34, t1=38.2, scene='day', cam=path([(0, (15.0, 5.6, -50.5), (-9.5, 13.0, -20), 55), (1, (12.0, 5.6, -48.4), (-10.5, 12.7, -20), 57)]), look=lambda u, t: monsoon(1.0, cx=.05 * t)),
  dict(name='rain2', t0=38.2, t1=41.8, scene='day', cam=path([(0, (-17.2, 19.7, -26.9), (-2.6, 15.3, -34.8), 62), (1, (-14.2, 19.6, -27.3), (.4, 14.8, -35.2), 62)]), look=lambda u, t: monsoon(1.0, cx=.05 * t, expo=1.35)),
  dict(name='gold', t0=41.8, t1=46.8, scene='day', cam=path([(0, (33, 34, -86), (-14, 19.0, -14), 48), (1, (21, 9.6, -53.6), (-10.5, 14.2, -19), 58)]), look=lambda u, t: dusk(ease(u))),
  dict(name='house', t0=46.8, t1=50.2, scene='night', cam=path([(0, (21, 9.6, -53.6), (-10.5, 14.2, -19), 58), (1, (17.4, 7.6, -51.4), (-10.6, 14.8, -19.4), 61)]), look=lambda u, t: night(ease(.35 + u * 3))),
  dict(name='steps', t0=50.2, t1=52.8, scene='night', cam=path([(0, (9.0, 4.6, -33.6), (2.0, 4.6, -10), 60), (1, (7.6, 5.0, -29.4), (2.2, 4.9, -8), 61)]), look=lambda u, t: night(1, expo=1.9)),
  dict(name='rangoli', t0=52.8, t1=55.6, scene='night', cam=path([(0, (-9.4, 4.6, -38.4), (-22.0, 3.2, -33.6), 58), (1, (-14.6, 6.0, -39.8), (-22.6, 2.4, -34.0), 62)]), look=lambda u, t: night(1, expo=1.9, fw=0, warm=-.6, w=weights([.026, .030, .050], [[0] * 3] * 5, A([.80, .85, .86]) * .22, A([.62, .72, .72]) * .24))),
  dict(name='diwali', t0=55.6, t1=60, scene='night', cam=path([(0, (14.0, 7.4, -46.8), (-10, 15.6, -20), 65), (1, (24.4, 10.6, -57.0), (-11.0, 20.0, -18), 64)]), look=lambda u, t: night(1)),
]
def frames(shot, step=1):                                     # with the tail the next shot fades over
    i = SHOTS.index(shot); last = i == len(SHOTS) - 1; n0 = round(shot['t0'] * FPS); n1 = round(shot['t1'] * FPS) + (0 if last else round(X * FPS)); d = (n1 - n0 - 1)
    for f in range(n0, n1, step):
        u = (f - n0) / d; t = f / FPS; c = shot['cam'](u); k = {**dict(t=t if shot['scene'] == 'day' else t - 44.2, e=c[:3], a=c[3:6], fov=c[6], frame=f), **shot['look'](u, t)}
        k['fade'] = min(1, t / 1.0) * min(1, (60 - t) / 1.3) if f / FPS > 58.7 or t < 1 else 1; yield f, k
