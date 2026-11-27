#!/usr/bin/env python3
"""
Build the *generated* KBMTF curvature k_gen and compare it to the reconstructed
one, starting from the flat-table ntuples written by

    L1TriggerScouting/Utilities/python/kbmtFlatTableProducerSimulation_cfg.py

Nothing new has to be simulated: the ntuples already carry the Gen table
(Gen_pt, Gen_charge, Gen_pdgid, Gen_eta, Gen_phi, Gen_beta), so k_gen is
obtained analytically by inverting the same ptLUT the KF uses to turn its
curvature into a pT.  "k_gen" here means: *the curvature the KF would have to
produce in order for ptLUT to return the generated pT* -- i.e. exactly the
reference for L1KBMTFSkimmed_hwK, in the same hardware units.

--------------------------------------------------------------------------
The forward chain, transcribed from L1TMuonBarrelKalmanAlgo::ptLUT()
(L1Trigger/L1TMuonBarrel/src/L1TMuonBarrelKalmanAlgo.cc) and
L1TMuonBarrelKalmanAlgo::setFloatingPointValues():

    q    = (K >= 0) ? +1 : -1
    K   -= q * (1.23e-3 / LSB)          # misalignment correction
    FK   = clip(|K|, FK_MIN, FK_MAX)    # <-- the pT ceiling lives in FK_MIN
    F    = FK * LSB                     # LSB = 1.25 / 2**13
    Fc   = A * F / (1 + B * F)          # material + B-field, A=.8569 B=.1144
    pt   = 2 / Fc                       # ptLUT return value
    track.pt() = pt / 2                 # setFloatingPointValues()

so the branch L1KBMTFSkimmed_pt equals 1 / Fc.  Inverting:

    Fc   = 1 / pt
    F    = Fc / (A - B * Fc)
    FK   = F / LSB
    K    = q * (FK + 1.23e-3 / LSB)

--------------------------------------------------------------------------
Two things this script deliberately works around:

1. L1KBMTFSkimmed_hwK is *truncated to an integer*.  In
   L1TriggerScouting/Utilities/plugins/ConverterKbmtfTracksToFlatTable.cc the
   buffer is declared `std::vector<int16_t> curvature;` (l.122) and filled with
   `curvature.push_back(track.curvatureAtVertex());` (l.238) before being
   written out as a double column (l.347).  The double-precision curvature is
   destroyed at that point.  L1KBMTFSkimmed_pt is filled from the untruncated
   value, so this script recovers the continuous k_reco by inverting pt rather
   than by reading hwK.

2. FK_MIN reimposes a hard pT ceiling.  With the value used for the ntuples in
   .../SlowHSCP_Sim/IterativeChain the ceiling is 764.94 GeV (FK_MIN = 10).
   Every track sitting exactly at the ceiling has *no* curvature information
   left and is flagged as `saturated`; including those in any response fit is
   meaningless.

--------------------------------------------------------------------------
Usage:

  python3 gen_curvature.py \
      --input /eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/SlowHSCP_Sim/IterativeChain/HSCP_tauPrime_5000 \
      --output kgen_tauPrime_5000.root

  # Z->mumu reference sample, matching generated muons instead of HSCP
  python3 gen_curvature.py --input <dir> --pdgid 13 --output kgen_dy.root
"""

import argparse
import glob
import math
import os
import sys

import numpy as np
import ROOT

ROOT.gROOT.SetBatch(True)


# --------------------------------------------------------------------------
# 1. ptLUT constants and its exact inverse
# --------------------------------------------------------------------------

LSB = 1.25 / float(1 << 13)     # 1.52587890625e-4
MISALIGN_K = 1.23e-3 / LSB      # 8.0609... , in hardware curvature units
A = 0.8569                      # material + B-field numerator
B = 0.1144                      # material + B-field denominator
FK_MAX = 2047.0
PT_FLOOR = 4.0                  # ptLUT clamps pt at 8, setFloatingPointValues halves it


def pt_from_fk(fk):
    """|FK| (hardware, misalignment already removed) -> track.pt() in GeV."""
    fk = np.clip(np.asarray(fk, dtype=float), 1e-12, FK_MAX)
    f = fk * LSB
    fc = A * f / (1.0 + B * f)
    return np.maximum(1.0 / fc, PT_FLOOR)


def fk_from_pt(pt):
    """track.pt() in GeV -> |FK| (hardware, misalignment already removed)."""
    pt = np.asarray(pt, dtype=float)
    fc = 1.0 / pt
    # A - B*fc > 0 for pt > B/A = 0.1335 GeV, always true here
    return fc / (A - B * fc) / LSB


def k_from_pt(pt, charge):
    """Signed hardware curvature at the vertex for a track of given pt/charge."""
    return np.asarray(charge, dtype=float) * (fk_from_pt(pt) + MISALIGN_K)


def k_physical(pt, charge):
    """Signed physical curvature q/pT in 1/GeV -- units-independent cross-check."""
    return np.asarray(charge, dtype=float) / np.asarray(pt, dtype=float)


# --------------------------------------------------------------------------
# 2. Reading the ntuples
# --------------------------------------------------------------------------

BRANCHES = [
    "Gen_pdgid", "Gen_charge", "Gen_pt", "Gen_eta", "Gen_phi", "Gen_beta", "Gen_mass",
    "L1KBMTFSkimmed_pt", "L1KBMTFSkimmed_eta", "L1KBMTFSkimmed_phi",
    "L1KBMTFSkimmed_etaAtVtx", "L1KBMTFSkimmed_phiAtVtx",
    "L1KBMTFSkimmed_hwCharge", "L1KBMTFSkimmed_hwK",
    "L1KBMTFSkimmed_beta", "L1KBMTFSkimmed_eLoss", "L1KBMTFSkimmed_nStub",
]


def collect_files(patterns, max_files):
    files = []
    for p in patterns:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, "*.root")))
        else:
            files += sorted(glob.glob(p))
    if not files:
        sys.exit("no input files matched %s" % patterns)
    if max_files > 0:
        files = files[:max_files]
    return files


def read_events(files, tree="Events"):
    """Return a dict of per-event arrays-of-arrays for the branches we need."""
    chain = ROOT.TChain(tree)
    for f in files:
        chain.Add(f)

    available = {b.GetName() for b in chain.GetListOfBranches()}
    missing = [b for b in BRANCHES if b not in available]
    if missing:
        sys.exit("input is missing branches: %s\n"
                 "(was it produced by kbmtFlatTableProducerSimulation_cfg.py?)"
                 % ", ".join(missing))

    df = ROOT.RDataFrame(chain)
    return df.AsNumpy(BRANCHES)


# --------------------------------------------------------------------------
# 3. Gen <-> KF matching
# --------------------------------------------------------------------------

def delta_phi(a, b):
    d = a - b
    return (d + math.pi) % (2.0 * math.pi) - math.pi


def match(data, pdgids, max_eta, dr_cut, min_gen_pt):
    """
    One row per selected generated particle that has a KF track within dr_cut.
    Returns a dict of flat numpy arrays.
    """
    cols = {k: [] for k in (
        "genPt", "genEta", "genPhi", "genCharge", "genBeta", "genMass", "genPdgId",
        "recoPt", "recoEta", "recoPhi", "recoCharge", "recoBeta", "recoELoss",
        "recoNStub", "hwKStored", "dR", "nKF",
    )}

    n_events = len(data["Gen_pt"])
    n_gen_sel = 0

    for i in range(n_events):
        g_pdg = np.asarray(data["Gen_pdgid"][i])
        if g_pdg.size == 0:
            continue

        g_pt = np.asarray(data["Gen_pt"][i], dtype=float)
        g_eta = np.asarray(data["Gen_eta"][i], dtype=float)
        g_phi = np.asarray(data["Gen_phi"][i], dtype=float)
        g_q = np.asarray(data["Gen_charge"][i], dtype=float)

        keep = (np.isin(np.abs(g_pdg), pdgids)
                & (np.abs(g_eta) < max_eta)
                & (g_pt > min_gen_pt)
                & (g_q != 0))
        idx_gen = np.nonzero(keep)[0]
        if idx_gen.size == 0:
            continue
        n_gen_sel += idx_gen.size

        r_pt = np.asarray(data["L1KBMTFSkimmed_pt"][i], dtype=float)
        if r_pt.size == 0:
            continue
        r_eta = np.asarray(data["L1KBMTFSkimmed_etaAtVtx"][i], dtype=float)
        r_phi = np.asarray(data["L1KBMTFSkimmed_phiAtVtx"][i], dtype=float)

        used = set()
        for j in idx_gen:
            d = np.hypot(r_eta - g_eta[j], delta_phi(r_phi, g_phi[j]))
            order = np.argsort(d)
            best = None
            for cand in order:
                if cand in used:
                    continue
                best = cand
                break
            if best is None or d[best] > dr_cut:
                continue
            used.add(best)

            cols["genPt"].append(g_pt[j])
            cols["genEta"].append(g_eta[j])
            cols["genPhi"].append(g_phi[j])
            cols["genCharge"].append(g_q[j])
            cols["genBeta"].append(float(np.asarray(data["Gen_beta"][i])[j]))
            cols["genMass"].append(float(np.asarray(data["Gen_mass"][i])[j]))
            cols["genPdgId"].append(float(g_pdg[j]))

            cols["recoPt"].append(r_pt[best])
            cols["recoEta"].append(r_eta[best])
            cols["recoPhi"].append(r_phi[best])
            cols["recoCharge"].append(float(np.asarray(data["L1KBMTFSkimmed_hwCharge"][i])[best]))
            cols["recoBeta"].append(float(np.asarray(data["L1KBMTFSkimmed_beta"][i])[best]))
            cols["recoELoss"].append(float(np.asarray(data["L1KBMTFSkimmed_eLoss"][i])[best]))
            cols["recoNStub"].append(float(np.asarray(data["L1KBMTFSkimmed_nStub"][i])[best]))
            cols["hwKStored"].append(float(np.asarray(data["L1KBMTFSkimmed_hwK"][i])[best]))
            cols["dR"].append(d[best])
            cols["nKF"].append(float(r_pt.size))

    out = {k: np.asarray(v, dtype=float) for k, v in cols.items()}
    out["_nEvents"] = n_events
    out["_nGenSelected"] = n_gen_sel
    return out


# --------------------------------------------------------------------------
# 4. Derived curvature columns
# --------------------------------------------------------------------------

def add_curvatures(m, fk_min):
    """
    k_gen  : hardware curvature the KF should have produced (from genPt, genCharge)
    k_reco : hardware curvature the KF actually produced, recovered from recoPt
             (continuous -- unlike the truncated hwK branch) and signed by hwCharge
    """
    m["kGen"] = k_from_pt(m["genPt"], m["genCharge"])
    m["kGenPhys"] = k_physical(m["genPt"], m["genCharge"])

    fk_reco = fk_from_pt(m["recoPt"])
    m["kReco"] = m["recoCharge"] * (fk_reco + MISALIGN_K)
    m["kRecoPhys"] = k_physical(m["recoPt"], m["recoCharge"])

    pt_ceiling = float(pt_from_fk(fk_min))
    m["saturatedHigh"] = (m["recoPt"] > pt_ceiling - 1e-3).astype(float)
    m["saturatedLow"] = (m["recoPt"] < PT_FLOOR + 1e-3).astype(float)
    m["chargeOK"] = (m["recoCharge"] == m["genCharge"]).astype(float)

    m["dK"] = m["kReco"] - m["kGen"]
    m["dKPhys"] = m["kRecoPhys"] - m["kGenPhys"]
    m["response"] = m["recoPt"] / m["genPt"] - 1.0

    m["_ptCeiling"] = pt_ceiling
    return m


# --------------------------------------------------------------------------
# 5. Diagnostics
# --------------------------------------------------------------------------

def quantiles(x):
    if x.size < 3:
        return float("nan"), float("nan")
    q16, q50, q84 = np.percentile(x, [16, 50, 84])
    return q50, 0.5 * (q84 - q16)


def report(m, fk_min):
    n = m["genPt"].size
    print()
    print("=" * 74)
    print("ptLUT working point")
    print("=" * 74)
    print("  LSB                = %.10e" % LSB)
    print("  misalignment shift = %.4f hw units (1.23e-3 / LSB)" % MISALIGN_K)
    print("  FK_MIN             = %.1f  ->  pT ceiling  = %8.2f GeV  (|k| = %.2f)"
          % (fk_min, m["_ptCeiling"], fk_min + MISALIGN_K))
    print("  FK_MAX             = %.1f  ->  pT floor    = %8.2f GeV"
          % (FK_MAX, float(pt_from_fk(FK_MAX))))

    print()
    print("=" * 74)
    print("matching")
    print("=" * 74)
    print("  events read              : %d" % int(m["_nEvents"]))
    print("  generated particles kept : %d" % int(m["_nGenSelected"]))
    print("  matched to a KF track    : %d  (%.1f%%)"
          % (n, 100.0 * n / max(m["_nGenSelected"], 1)))
    if n == 0:
        print("  nothing matched -- loosen --dr or check --pdgid / --max-eta")
        return

    sat = m["saturatedHigh"] > 0
    low = m["saturatedLow"] > 0
    good = ~sat & ~low

    print()
    print("=" * 74)
    print("saturation  (these tracks carry NO curvature information)")
    print("=" * 74)
    print("  at the high-pT ceiling (%.1f GeV) : %6d / %d = %5.1f%%"
          % (m["_ptCeiling"], sat.sum(), n, 100.0 * sat.sum() / n))
    print("  at the low-pT floor  (%.1f GeV)  : %6d / %d = %5.1f%%"
          % (PT_FLOOR, low.sum(), n, 100.0 * low.sum() / n))
    print("  usable                            : %6d / %d = %5.1f%%"
          % (good.sum(), n, 100.0 * good.sum() / n))

    print()
    print("=" * 74)
    print("charge")
    print("=" * 74)
    for q, name in ((+1.0, "gen q = +1"), (-1.0, "gen q = -1")):
        sel = (m["genCharge"] == q) & good
        if sel.sum():
            print("  %s : %6d matched, charge mis-ID %5.1f%%"
                  % (name, sel.sum(), 100.0 * (1.0 - m["chargeOK"][sel].mean())))

    print()
    print("=" * 74)
    print("k_reco vs k_gen, straight-line fit, unsaturated tracks only")
    print("  slope != 1 -> scale error;  intercept != 0 -> additive curvature bias")
    print("=" * 74)
    for q, name in ((+1.0, "q = +1"), (-1.0, "q = -1"), (0.0, "both  ")):
        sel = good if q == 0.0 else (good & (m["genCharge"] == q))
        if sel.sum() < 10:
            print("  %s : too few entries (%d)" % (name, sel.sum()))
            continue
        slope, icept = np.polyfit(m["kGen"][sel], m["kReco"][sel], 1)
        med, spread = quantiles(m["dK"][sel])
        print("  %s : n=%6d  slope = %+7.4f   intercept = %+8.3f hw units"
              % (name, sel.sum(), slope, icept))
        print("           median(dK) = %+7.3f   (q84-q16)/2 = %6.3f hw units"
              % (med, spread))
    print("  1 hw unit of intercept corresponds to a pT shift of ~%.1f%% at |k| = 20"
          % (100.0 / 20.0))

    print()
    print("=" * 74)
    print("median response, binned in genPt (never in recoPt)")
    print("=" * 74)
    edges = np.array([0, 25, 50, 75, 100, 150, 200, 300, 500, 750, 1000, 1500,
                      2000, 3000, 1e9])
    print("  %-16s %7s %9s %9s %9s %9s"
          % ("genPt bin [GeV]", "n", "sat.frac", "med.resp", "spread", "med.dK"))
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = (m["genPt"] >= lo) & (m["genPt"] < hi)
        if sel.sum() < 5:
            continue
        satf = m["saturatedHigh"][sel].mean()
        g = sel & good
        med, spread = quantiles(m["response"][g])
        medk, _ = quantiles(m["dK"][g])
        label = "%.0f - %.0f" % (lo, hi) if hi < 1e8 else "%.0f - inf" % lo
        print("  %-16s %7d %9.2f %9.3f %9.3f %9.3f"
              % (label, sel.sum(), satf, med, spread, medk))

    print()
    print("=" * 74)
    print("hwK branch integrity")
    print("=" * 74)
    frac_int = float(np.mean(m["hwKStored"] == np.round(m["hwKStored"])))
    dk_trunc = m["kReco"] - m["hwKStored"]
    print("  stored hwK values that are exact integers : %.1f%%" % (100.0 * frac_int))
    print("  k_reco(from pT) - hwK : mean %+.3f, rms %.3f"
          % (dk_trunc.mean(), dk_trunc.std()))
    if frac_int > 0.99:
        print("  -> hwK is integer-valued: the int16_t buffer in")
        print("     ConverterKbmtfTracksToFlatTable.cc:122 truncates")
        print("     track.curvatureAtVertex().  Use kReco from this script, or fix")
        print("     the buffer to std::vector<double> and re-run the producer.")
    print()


# --------------------------------------------------------------------------
# 6. Output
# --------------------------------------------------------------------------

TREE_COLS = [
    "genPt", "genEta", "genPhi", "genCharge", "genBeta", "genMass", "genPdgId",
    "recoPt", "recoEta", "recoPhi", "recoCharge", "recoBeta", "recoELoss",
    "recoNStub", "hwKStored", "dR", "nKF",
    "kGen", "kGenPhys", "kReco", "kRecoPhys",
    "dK", "dKPhys", "response", "saturatedHigh", "saturatedLow", "chargeOK",
]


def write_output(m, path):
    fout = ROOT.TFile(path, "RECREATE")
    tree = ROOT.TTree("kf", "gen vs reco KBMTF curvature")

    buf = {}
    for c in TREE_COLS:
        buf[c] = np.zeros(1, dtype=np.float64)
        tree.Branch(c, buf[c], "%s/D" % c)

    for i in range(m["genPt"].size):
        for c in TREE_COLS:
            buf[c][0] = m[c][i]
        tree.Fill()

    good = (m["saturatedHigh"] == 0) & (m["saturatedLow"] == 0)

    kmax = max(30.0, float(np.percentile(np.abs(m["kGen"]), 99)) * 1.2)
    h_kk = ROOT.TH2D("h_kReco_vs_kGen", "k_{reco} vs k_{gen};k_{gen} [hw];k_{reco} [hw]",
                     100, -kmax, kmax, 100, -kmax, kmax)
    h_dk = ROOT.TH2D("h_dK_vs_kGen", "#Deltak vs k_{gen};k_{gen} [hw];k_{reco}-k_{gen} [hw]",
                     100, -kmax, kmax, 100, -20, 20)
    h_dk_eta = ROOT.TH2D("h_dK_vs_eta", "#Deltak vs #eta;#eta_{gen};k_{reco}-k_{gen} [hw]",
                         50, -1.0, 1.0, 100, -20, 20)
    h_dk_beta = ROOT.TH2D("h_dK_vs_beta", "#Deltak vs #beta;#beta_{gen};k_{reco}-k_{gen} [hw]",
                          50, 0.0, 1.0, 100, -20, 20)
    h_resp = ROOT.TH2D("h_response_vs_genPt",
                       "response vs genPt;p_{T}^{gen} [GeV];p_{T}^{reco}/p_{T}^{gen} - 1",
                       60, 0, 3000, 100, -1.0, 2.0)
    h_ptpt = ROOT.TH2D("h_recoPt_vs_genPt", "p_{T} correlation;p_{T}^{gen} [GeV];p_{T}^{reco} [GeV]",
                       60, 0, 3000, 60, 0, 1.2 * max(m["_ptCeiling"], 100.0))

    for i in np.nonzero(good)[0]:
        h_kk.Fill(m["kGen"][i], m["kReco"][i])
        h_dk.Fill(m["kGen"][i], m["dK"][i])
        h_dk_eta.Fill(m["genEta"][i], m["dK"][i])
        h_dk_beta.Fill(m["genBeta"][i], m["dK"][i])
        h_resp.Fill(m["genPt"][i], m["response"][i])
    for i in range(m["genPt"].size):
        h_ptpt.Fill(m["genPt"][i], m["recoPt"][i])

    fout.Write()
    fout.Close()
    print("wrote %s  (TTree 'kf', %d entries + control histograms)"
          % (path, m["genPt"].size))


# --------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(
        description="compute k_gen and compare it to the KBMTF curvature",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    ap.add_argument("--input", nargs="+", required=True,
                    help="directories and/or glob patterns of flat-table ROOT files")
    ap.add_argument("--output", default="kgen.root", help="output ROOT file")
    ap.add_argument("--max-files", type=int, default=20,
                    help="stop after this many input files (0 = all)")
    ap.add_argument("--pdgid", default="17",
                    help="comma-separated |pdgId| to take as the signal particle "
                         "(17 = tau', 13 = muon)")
    ap.add_argument("--max-eta", type=float, default=0.9,
                    help="|eta| acceptance for the generated particle")
    ap.add_argument("--min-gen-pt", type=float, default=5.0,
                    help="minimum generated pT [GeV]")
    ap.add_argument("--dr", type=float, default=0.5,
                    help="dR(gen, KF-at-vertex) matching cone")
    ap.add_argument("--fk-min", type=float, default=10.0,
                    help="low clamp on FK inside ptLUT; sets the pT ceiling. "
                         "10 reproduces the ntuples in SlowHSCP_Sim/IterativeChain "
                         "(ceiling 764.94 GeV); the current source says 8 "
                         "(ceiling 956.14 GeV)")
    args = ap.parse_args()

    pdgids = np.array([int(x) for x in args.pdgid.split(",")])

    files = collect_files(args.input, args.max_files)
    print("reading %d file(s), first: %s" % (len(files), files[0]))

    data = read_events(files)
    m = match(data, pdgids, args.max_eta, args.dr, args.min_gen_pt)
    if m["genPt"].size == 0:
        report(m, args.fk_min)
        sys.exit(1)

    m = add_curvatures(m, args.fk_min)

    observed_max = float(m["recoPt"].max())
    if abs(observed_max - m["_ptCeiling"]) > 0.5:
        print("WARNING: highest recoPt in the sample is %.2f GeV but --fk-min=%.1f "
              "implies a ceiling of %.2f GeV.  Set --fk-min to match the build that "
              "produced these files (FK_MIN = %.2f reproduces %.2f GeV)."
              % (observed_max, args.fk_min, m["_ptCeiling"],
                 float(fk_from_pt(observed_max)), observed_max))

    report(m, args.fk_min)
    write_output(m, args.output)


if __name__ == "__main__":
    main()
