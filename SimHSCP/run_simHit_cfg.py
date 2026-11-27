import FWCore.ParameterSet.Config as cms
from Configuration.Eras.Era_Run3_2024_cff import Run3_2024

process = cms.Process("DTSIMHITSTUB", Run3_2024)

process.load("Configuration.StandardSequences.GeometryRecoDB_cff")
process.load("Configuration.StandardSequences.MagneticField_cff")
process.load("Configuration.StandardSequences.FrontierConditions_GlobalTag_cff")
process.load("FWCore.MessageService.MessageLogger_cfi")

from Configuration.AlCa.GlobalTag import GlobalTag
process.GlobalTag = GlobalTag(process.GlobalTag, "140X_mcRun3_2024_realistic_v26", "")

process.maxEvents = cms.untracked.PSet(input=cms.untracked.int32(-1))

process.source = cms.Source(
    "PoolSource",
    fileNames=cms.untracked.vstring("file:##MYINPUT##"),  # needs g4SimHits_MuonDTHits + SimTracks kept
)

process.TFileService = cms.Service(
    "TFileService",
    fileName=cms.string("my_output.root"),  # written in the condor scratch dir, xrdcp to EOS after
)

process.dtSimHitStubComparator = cms.EDAnalyzer(
    "DTSimHitStubComparator",
    simHitLabel=cms.InputTag("g4SimHits", "MuonDTHits"),
    simTrackLabel=cms.InputTag("g4SimHits"),
    tpLabel=cms.InputTag("simDtTriggerPrimitiveDigis"),  # match whatever your KF's stub producer actually reads
    hscpPdgId=cms.untracked.int32(17),  # matches '17:m0 = ...' in your Pythia8 gun config
    matchAllBX=cms.untracked.bool(True),  # keep every BX -- you want dirResidual vs bx / beta, not a single baseline
)

process.p = cms.Path(process.dtSimHitStubComparator)