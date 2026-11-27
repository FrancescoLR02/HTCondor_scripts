import os


#! Inside folder "CombineDatacard" there are all the files needed to hadd the datacard (slow.root) to perform analysis in Combine
#! Inside folder "SlowClassification" there are only the files analyzed from all the run (with an hadd file, the same used in CombineDatacard!)


SR = True

# Define directories and executable
input_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/HaddSkimNotMisaligned'

if SR:
    output_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/DataComparison_Misalign/noMisalignment'
    exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ModSlowAnalysis_classification.exe'

else:
    output_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/reKBMTF/ValidationSlowClassification'
    exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/SlowAnalysis_classificationVR.exe'

    

xrootd_prefix = "root://eosuser.cern.ch/"

os.makedirs("logs", exist_ok=True)
os.makedirs("wrappers", exist_ok=True)
os.makedirs(output_dir, exist_ok=True)


# HTCondor submit file template
submit_template = """\
universe   = vanilla
executable = {wrapper}
output     = logs/{job_name}.out
error      = logs/{job_name}.err
log        = logs/{job_name}.log
+JobFlavour = "workday"
+AccountingGroup = "group_u_CMST3.all"
queue
"""

# The explicit list of files from your bash script
files_to_process = [

    '398652_903_0.root',
    '398652_903_1.root',
    '398652_903_2.root',
    '398652_903_3.root',
    '398652_903_4.root',
    '398652_903_5.root',
]

# Iterate over the specific input files
for input_file in files_to_process:
    job_name = os.path.splitext(input_file)[0]
    
    input_path_xrootd = f"{xrootd_prefix}{os.path.join(input_dir, input_file)}"
    output_path_xrootd = f"{xrootd_prefix}{os.path.join(output_dir, input_file)}"

    # Create the Wrapper Script
    wrapper_script = f"wrappers/wrapper_{job_name}.sh"
    with open(wrapper_script, "w") as wf:
        wf.write(f"""#!/bin/bash
echo "Setting up CMS environment from EOS..."
source /cvmfs/cms.cern.ch/cmsset_default.sh

cd /eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src
eval `scramv1 runtime -sh`
cd $_CONDOR_SCRATCH_DIR

echo "Running analysis..."
# Note the inclusion of the 'data_obs' argument here
{exe_script} {input_path_xrootd} temp.root data_obs

echo "Transferring file back to EOS..."
xrdcp -f temp.root {output_path_xrootd}

rm temp.root
echo "Done!"
""")
    os.chmod(wrapper_script, 0o755)

    # Create the Submit File
    submit_file = f"submit_{job_name}.sub"
    with open(submit_file, "w") as f:
        f.write(submit_template.format(
            wrapper=wrapper_script,
            job_name=job_name
        ))

    # Submit to HTCondor
    os.system(f"condor_submit {submit_file}")

print("\nAll jobs successfully submitted from AFS!")