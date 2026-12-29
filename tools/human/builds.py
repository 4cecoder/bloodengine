"""Body builds by sex, from people who were measured: writes engine/human/builds.blood.

  builds.py GNM_BODY.npz ANSUR_FOLDER OUT.blood [SHEET.npz]

ANSUR II (US Army, 2012, public) has 93 measures of 4,082 men and 1,986 women. For each sex and build the people who fit it are
picked, and the most likely body of the GNM model (whose modes are unit normal) with their mean measures is found, then how the body moves
with each of the ways in which these people differ most from each other. So shoulders, chest, waist, hips and limbs go together as they do in people.
"""
import csv, sys
import numpy as np
from scipy.spatial import ConvexHull

# name: (survey column, how sure, in mm)
TAPES = {"chest": ("chestcircumference", 6), "waist": ("waistcircumference", 6), "seat": ("buttockcircumference", 6), "neck": ("neckcircumference", 6),
         "thigh": ("thighcircumference", 6), "calf": ("calfcircumference", 6), "upper arm": ("bicepscircumferenceflexed", 6), "wrist": ("wristcircumference", 5), "ankle": ("anklecircumference", 6)}
# The mesh's arm hangs loose and the survey's is flexed: about 6% less round (assumed).
LOOSE = 0.94
WAYS = 6
BUILDS = ["lean", "athletic", "average", "heavy"]


def people(folder, sex):
    rows = list(csv.DictReader(open(f"{folder}/{sex}.csv", encoding="latin-1")))
    get = lambda k: np.array([float(r[k]) for r in rows])
    return get


class Body:
    def __init__(self, path):
        d = np.load(path, allow_pickle=True)
        names = [str(x) for x in d["identity_names"]]
        # Hands, fingers, face, teeth and eyes are left to others.
        self.use = [i for i, n in enumerate(names) if n.startswith("body_") or (n.startswith("skel_") and "_hand_" not in n)]
        self.names = [names[i] for i in self.use]
        self.V, self.B = d["template_vertex_positions"].astype(float), d["vertex_identity_basis"][self.use].astype(float)
        self.J, self.K = d["template_joint_positions"].astype(float), d["joint_identity_basis"][self.use].astype(float)
        self.jn = [str(x) for x in d["joint_names"]]
        W = d["skinning_weights"]
        skel = d["skeletal_pca_mapping"]
        whole = [i for i in range(len(names)) if names[i].startswith("skel_")]
        # How limb lengths go together: the model's own mapping of unit normals.
        cov = np.eye(len(self.use))
        at = {n: i for i, n in enumerate(self.names)}
        M = skel.T @ skel
        for a, i in enumerate(whole):
            for b, j in enumerate(whole):
                if names[i] in at and names[j] in at:
                    cov[at[names[i]], at[names[j]]] = M[a, b]
        self.prior = cov + 1e-6 * np.eye(len(cov))
        parts = lambda words: np.array([any(w in n for w in words) for n in self.jn])
        arm = W[parts(["arm", "elbow", "hand"])].sum(0)
        legs = {s: W[[self.jn.index(f"{s}_{p}") for p in ("leg", "knee")]].sum(0) for s in ("left",)}
        self.sets = {}
        y = self.V[:, 1]
        j = lambda n: self.J[self.jn.index(n)]
        skin = d["vertex_groups"][[str(x) for x in d["vertex_group_names"]].index("skin")] > 0.5 if "skin" in [str(x) for x in d["vertex_group_names"]] else np.ones(len(y), bool)
        trunk = skin & (arm < 0.3)
        band = lambda pick, at, axis, half: pick & (np.abs((self.V - at) @ axis) < half)
        up = np.array([0.0, 1, 0])
        self.sets["chest"] = (band(trunk, j("spine_3") + [0, 0.075, 0], up, 0.012), up)
        self.sets["waist"] = (band(trunk, j("spine_1") + [0, 0.07, 0], up, 0.012), up)
        self.sets["seat"] = (band(trunk, j("hips") + [0, -0.025, 0], up, 0.012), up)
        # Under the larynx, tilted as the tape lies: a level cut would take in the chin.
        tilt = np.array([0, np.cos(np.radians(20)), np.sin(np.radians(20))])
        self.sets["neck"] = (band(trunk & (np.abs(self.V[:, 0]) < 0.12), j("neck") + [0, 0.09, 0], tilt, 0.008), tilt)

        self.belly = band(trunk, j("hips") + [0, 0.035, 0], up, 0.012) & (np.abs(self.V[:, 0]) < 0.03)

        def limb(a, b, t, pick):
            axis = j(b) - j(a)
            axis /= np.linalg.norm(axis)
            return band(pick, j(a) + t * (j(b) - j(a)), axis, 0.012), axis
        left = self.V[:, 0] > 0.0
        leg = skin & left & (arm < 0.3)
        self.sets["thigh"] = limb("left_leg", "left_knee", 0.22, leg & (y < j("hips")[1] - 0.06))
        self.sets["calf"] = limb("left_knee", "left_foot", 0.30, leg)
        self.sets["ankle"] = limb("left_knee", "left_foot", 0.90, leg)
        self.sets["upper arm"] = limb("left_arm", "left_elbow", 0.55, skin & left & (arm > 0.7))
        self.sets["wrist"] = limb("left_elbow", "left_hand", 0.92, skin & left & (arm > 0.7))
        self.floor = np.argsort(y)[:200]
        self.crown = np.argsort(y)[-60:]

    def shape(self, z):
        return self.V + np.tensordot(z, self.B, 1), self.J + np.tensordot(z, self.K, 1)

    def measure(self, z, grad=False):
        """In mm, and how each changes with the modes."""
        V, J = self.shape(z)
        got, slopes = {}, {}
        for name, (pick, axis) in self.sets.items():
            ids = np.where(pick)[0]
            e1 = np.cross(axis, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(axis, e1)
            P = np.stack([V[ids] @ e1, V[ids] @ e2], 1)
            hull = ids[ConvexHull(P).vertices]
            Q = np.stack([V[hull] @ e1, V[hull] @ e2], 1)
            step = np.roll(Q, -1, 0) - Q
            long = np.linalg.norm(step, axis=1)
            got[name] = long.sum() * 1000
            if name == "upper arm": got[name] /= LOOSE
            if grad:
                D = np.stack([self.B[:, hull] @ e1, self.B[:, hull] @ e2], -1)
                g = ((np.roll(D, -1, 1) - D) * (step / long[:, None])[None]).sum((1, 2)) * 1000
                slopes[name] = g / LOOSE if name == "upper arm" else g

        def line(name, a, b, sa, sb, add=0.0):
            got[name] = (sa - sb) * 1000 + add
            slopes[name] = (a - b) * 1000
        j = self.jn.index
        line("stature", self.B[:, self.crown, 1].mean(1), self.B[:, self.floor, 1].mean(1), V[self.crown, 1].max(), V[self.floor, 1].min())
        line("shoulders", self.K[:, j("left_arm"), 0], self.K[:, j("right_arm"), 0], J[j("left_arm"), 0], J[j("right_arm"), 0], 39.0)
        line("leg", self.K[:, j("left_leg"), 1], self.B[:, self.floor, 1].mean(1), J[j("left_leg"), 1], V[self.floor, 1].min(), 0.0)
        # Widest across the hips, and how deep the waist is front to back.
        s = np.where(self.sets["seat"][0])[0]
        a, b = s[V[s, 0].argmax()], s[V[s, 0].argmin()]
        line("hips", self.B[:, a, 0], self.B[:, b, 0], V[a, 0], V[b, 0])
        s = np.where(self.sets["waist"][0])[0]
        s = s[np.abs(V[s, 0]) < 0.05]
        a, b = s[V[s, 2].argmax()], s[V[s, 2].argmin()]
        line("waist depth", self.B[:, a, 2], self.B[:, b, 2], V[a, 2], V[b, 2])
        # The belly under the navel, front against the back of the waist: in someone trim it goes no further out than the waist's front.
        front = s[V[s, 2].argmax()]
        low = np.where(self.belly)[0]
        c = low[V[low, 2].argmax()]
        line("belly", self.B[:, c, 2], self.B[:, front, 2], V[c, 2], V[front, 2])
        s = np.where(self.sets["seat"][0])[0]
        a, b = s[V[s, 2].argmax()], s[V[s, 2].argmin()]
        line("seat depth", self.B[:, a, 2], self.B[:, b, 2], V[a, 2], V[b, 2])
        a, b = (lambda q: (q[V[q, 0].argmax()], q[V[q, 0].argmin()]))(np.where(self.sets["waist"][0])[0])
        line("waist breadth", self.B[:, a, 0], self.B[:, b, 0], V[a, 0], V[b, 0])
        s = np.where(self.sets["chest"][0])[0]
        a, b = s[V[s, 2].argmax()], s[V[s, 2].argmin()]
        line("chest depth", self.B[:, a, 2], self.B[:, b, 2], V[a, 2], V[b, 2])
        return got, slopes


def survey(get):
    out = {k: get(c) for k, (c, _) in TAPES.items()}
    out |= {"stature": get("stature"), "shoulders": get("biacromialbreadth"), "leg": get("trochanterionheight"), "hips": get("hipbreadth"),
            "waist depth": get("waistdepth"), "seat depth": get("buttockdepth"), "waist breadth": get("waistbreadth"),
            # Not in the survey: how far the belly hangs out before the waist, taken from how full the waist is for the height (assumed).
            "belly": np.clip((get("waistcircumference") / get("stature") - 0.5) * 300, -4, 40), "chest depth": get("chestdepth")}
    return out


SURE = {k: s for k, (_, s) in TAPES.items()} | {"stature": 5, "shoulders": 4, "leg": 10, "hips": 5, "waist depth": 6, "seat depth": 6, "waist breadth": 6, "belly": 5, "chest depth": 6}


def solve(body, want, start=None):
    z = np.zeros(len(body.use)) if start is None else start.copy()
    names = list(want)
    for _ in range(14):
        got, slopes = body.measure(z, True)
        A = np.array([slopes[n] / SURE[n] for n in names])
        r = np.array([(want[n] - got[n]) / SURE[n] for n in names]) + A @ z
        P = body.prior
        new = P @ A.T @ np.linalg.solve(A @ P @ A.T + np.eye(len(names)), r)
        z += 0.7 * (new - z)
    return z


def main(npz, folder, out, sheet=None):
    body = Body(npz)
    got, _ = body.measure(np.zeros(len(body.use)))
    print("the model's average:", {k: round(v) for k, v in got.items()})
    table, kept = [], {}
    for sex in ("FEMALE", "MALE"):
        get = people(folder, sex)
        age, h, w = get("Age"), get("stature") / 1000, get("weightkg") / 10
        bmi, belly, taper = w / h ** 2, get("waistcircumference") / get("stature"), get("shouldercircumference") / get("waistcircumference")
        man = sex == "MALE"
        trim = belly < (0.48 if man else 0.475)
        strong = taper > np.quantile(taper[trim], 0.55)
        picks = {"lean": trim & ~strong & (bmi > (20 if man else 18.5)), "athletic": trim & (taper > np.quantile(taper[trim], 0.7)) & (bmi > (22.5 if man else 19.5)),
                 "average": (belly > 0.48) & (belly < 0.53), "heavy": (belly > 0.57) & (belly < 0.64)}
        data = survey(get)
        names = list(data)
        for build in BUILDS:
            pick = picks[build]
            X = np.stack([data[n][pick] for n in names], 1)
            mean = X.mean(0)
            z = solve(body, dict(zip(names, mean)))
            # The ways they differ, in the order of how much, measured in what each measure varies by.
            sd = X.std(0) + 1e-3
            U, s, Vt = np.linalg.svd((X - mean) / sd / np.sqrt(len(X)), full_matrices=False)
            ways = []
            for k in range(WAYS):
                step = Vt[k] * s[k] * sd
                ways.append(solve(body, dict(zip(names, mean + step)), z) - z)
            back, _ = body.measure(z)
            worst = max(names, key=lambda n: abs(back[n] - mean[names.index(n)]) / SURE[n])
            print(f"{sex} {build}: {pick.sum()} people, bmi {bmi[pick].mean():.1f}, off by at most {back[worst] - mean[names.index(worst)]:.0f} mm ({worst}); ways hold {(s[:WAYS] ** 2).sum() / (s ** 2).sum():.0%}; size {np.sqrt(z @ np.linalg.solve(body.prior, z) / len(z)):.2f}")
            print("   ", {n: (round(m), round(back[n])) for n, m in zip(names, mean)})
            table.append(np.stack([z, *ways]))
            kept[f"{sex} {build}"] = body.shape(z)[0]
    full = np.array(table, dtype="<f4")
    limbs = [n for n in body.names if n.startswith("skel_")]
    order = [body.names.index(n) for n in limbs] + [body.names.index(f"body_{k:03d}") for k in range(100)]
    full = full[:, :, order]
    with open(out, "w") as f:
        f.write("/// Written by tools/human/builds.py from the ANSUR II survey; don't change it by hand.\nnamespace be.human\n\n")
        f.write(f"/// The limb lengths, then the model's hundred body modes: what each row of `BUILD_ROWS` is for.\npriv const BUILD_LIMBS: [str; {len(limbs)}] = [" + ", ".join(f'"{n}"' for n in limbs) + "]\n")
        f.write(f"priv const BUILD_WAYS: u64 = {WAYS}\npriv const BUILD_MODES: u64 = {len(order)}\n\n")
        flat = np.round(full.reshape(-1) * 1000).astype(int)
        f.write(f"/// In thousandths. Women lean, athletic, average, heavy, then men; for each, the middle one and the ways people of that build differ.\npriv const BUILD_ROWS: [i32; {len(flat)}] = [\n")
        for k in range(0, len(flat), 24):
            f.write("    " + ", ".join(map(str, flat[k:k + 24])) + ",\n")
        f.write("]\n")
    print("wrote", out, full.shape)
    if sheet:
        np.savez(sheet, **kept)


if __name__ == "__main__":
    main(*sys.argv[1:])
