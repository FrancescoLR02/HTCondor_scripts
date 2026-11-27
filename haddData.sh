#!/bin/bash

NAME="395343_445"
N=4

IN=/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/DATA_misalignment
OUT=/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/HaddSkim

for i in $(seq 0 $N); do
    hadd -j 8 ${OUT}/${NAME}_${i}.root ${IN}/${NAME}_${i}/*.root
done