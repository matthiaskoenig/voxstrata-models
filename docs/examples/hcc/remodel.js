"use strict";
// The demo consumes the three control volumes in the accompanying study.
// Each row holds nonlipid healthy, S, R, D, healthy lipid, plasma and other.
function initialize(study) {
  const geo = study.geometry,
    shares = study.initialize_once.tissue_shares;
  if (
    geo.shape_xyz.join() !== "3,1,1" ||
    geo.tissue_fraction.some((x) => x !== 1)
  )
    throw Error("The analytic example requires three tissue-only volumes.");
  return geo.volume_pL.map((volume, i) => {
    const m = geo.tumor_share_of_cells[i],
      d = geo.dead_share_of_tumor[i],
      r = geo.resistant_share_of_viable_tumor[i],
      fat = study.initialize_once.healthy_lipid_share;
    if (
      [m, d, r, fat].some((x) => !Number.isFinite(x) || x < 0 || x > 1) ||
      (geo.labels[i] !== "tumor" && m !== 0)
    )
      throw Error("Invalid geometry seed.");
    const cells = volume * shares.cells,
      H = cells * (1 - m),
      tumor = cells * m,
      viable = tumor * (1 - d);
    const row = [
      H * (1 - fat),
      viable * (1 - r),
      viable * r,
      tumor * d,
      H * fat,
      volume * shares.plasma,
      volume * (shares.interstitium + shares.bile + shares.matrix),
    ];
    if (
      Math.abs(sum(row) - volume) > 1e-10 ||
      row.some((x) => !Number.isFinite(x) || x < 0)
    )
      throw Error("Initial material budget does not close.");
    return row;
  });
}
const sum = (a) => a.reduce((s, x) => s + x, 0);
const total = (a, k) => sum(a.map((v) => v[k]));
// Source values in minutes and mM from pkdb_models 57c420096f, lenvatinib_body_flat.xml.
// Exact substep at constant unbound concentration. The sensitivity is patient-wide.
function evolve(c, minutes, freeNM, sensitivity) {
  const drug = freeNM * 1e-6,
    kg = 1.96326018235585e-6,
    kd = 1.18725651895233e-4;
  const clear = 1.42023014236641e-5,
    arrest = 1.00000000030113e-9 / sensitivity;
  const kill = (sensitivity * kd * drug) / (drug + 4e-6),
    net = kg - kill;
  const z = (net + clear) * minutes;
  const fromSensitive =
    kill * c[1] * minutes * (z === 0 ? 1 : Math.expm1(z) / z);
  c[3] = (c[3] + fromSensitive) * Math.exp(-clear * minutes);
  c[1] *= Math.exp(net * minutes);
  c[2] *= Math.exp(((kg * arrest) / (drug + arrest)) * minutes);
}
function step(
  initial,
  action,
  amount,
  flex,
  fluid,
  block,
  freeNM = 4,
  sensitivity = 1,
) {
  const v = initial.map((row) => row.slice());
  const c = v[1];
  if (action === "pd") evolve(c, amount * 1440, freeNM, sensitivity);
  if (action === "growth") c[1] += amount;
  if (action === "kill") {
    c[1] -= amount;
    c[3] += amount;
  }
  if (action === "clear") c[3] -= amount;
  if (action === "lipid") c[4] += amount;
  const g = sum(c) - sum(initial[1]);
  // Eliminate the two end voxels of the three-voxel pressure system.
  const d = Number(fluid),
    left = 1 / (1 + d),
    right = block ? 0 : 1 / (1 + d + flex);
  const conductance = d * (1 + left + right) + flex * right;
  if (!conductance && g !== 0) return null;
  const p = g === 0 ? 0 : g / conductance;
  const pressures = [p * left, p, p * right];
  const flows = [d * pressures[0], (d + flex) * pressures[2]];
  const after = v.map((row) => row.slice());
  // Split once from the same donor snapshot. Lipid travels with its host.
  for (const [j, q] of [
    [0, flows[0]],
    [2, flows[1]],
  ]) {
    const donor = v[q >= 0 ? 1 : j];
    const solids = sum(donor.slice(0, 5));
    for (let k = 0; k < 5; k++) {
      const delta = (q * donor[k]) / solids;
      after[1][k] -= delta;
      after[j][k] += delta;
    }
  }
  for (let i = 0; i < 3; i++) after[i][5] -= d * pressures[i];
  const growth = flex * pressures[2],
    drain = d * sum(pressures);
  const residuals = [
    g - drain - growth,
    ...after.map(
      (row, i) => sum(row) - sum(initial[i]) - (i === 2 ? growth : 0),
    ),
    ...[0, 1, 2, 3, 4, 6].map((k) => total(after, k) - total(v, k)),
    total(after, 5) - total(initial, 5) + drain,
  ];
  if (
    after.flat().some((x) => x < 0) ||
    residuals.some((x) => !Number.isFinite(x) || Math.abs(x) > 1e-10)
  )
    throw Error("Volume balance failed");
  return { after, flows, g, growth, drain };
}

function capacity(v, sensitive, resistant) {
  return v[0] + sensitive * v[1] + resistant * v[2];
}
if (typeof module !== "undefined")
  module.exports = { step, capacity, initialize, evolve };
