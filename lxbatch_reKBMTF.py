import os
import subprocess
from pathlib import Path


#!Run in Condor a batch of lumisections 

input_dir = '/eos/user/f/flarover/DATA/RawLumiSections/'
output_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/reKBMTF/reROC/'
exe_script = '/eos/user/f/flarover/HSCP_2025/reKBMTF/CMSSW_15_0_10/src/L1TriggerScouting/Utilities/python/SelectionStream2025/kbmtFlatTableProducerSelection_cfg.py'


xrootd_prefix = "root://eosuser.cern.ch/"

# 1. Create fully isolated directories
os.makedirs(output_dir, exist_ok=True)
os.makedirs(f"logs", exist_ok=True)
os.makedirs(f"wrappers", exist_ok=True)
os.makedirs(f"submit", exist_ok=True)

inputFiles = [file.name for file in Path(input_dir).glob('*.root')]

# 2. Fix the HTCondor template to use the isolated log directories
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

for i, input_file in enumerate(inputFiles):
      if input_file.endswith(".root"):
            job_name = os.path.splitext(input_file)[0]
            input_path_xrootd = f"root://eosuser.cern.ch/{os.path.join(input_dir, input_file)}"
            final_output_eos = f"root://eosuser.cern.ch/{os.path.join(output_dir, f'file_{i}.root')}"
            local_file_name = f"file_{i}.root"

            # 3. Write wrappers to the isolated wrapper directory
            wrapper_script = f"wrappers/wrapper_{job_name}.sh"
            with open(wrapper_script, "w") as wf:
                  wf.write(f"""#!/bin/bash
set -x
echo "Setting up CMS environment..."
source /cvmfs/cms.cern.ch/cmsset_default.sh
cd /eos/user/f/flarover/HSCP_2025/reKBMTF/CMSSW_15_0_10/src
eval `scramv1 runtime -sh`

cd $_CONDOR_SCRATCH_DIR

echo "Running analysis ..."
cmsRun {exe_script} inputFiles={input_path_xrootd} outputFile={local_file_name}
CMS_EXIT_CODE=$?

if [ $CMS_EXIT_CODE -eq 0 ]; then
echo "cmsRun finished successfully. Copying output to EOS..."
xrdcp -f {local_file_name} {final_output_eos}
rm {local_file_name}
else
echo "cmsRun failed with exit code $CMS_EXIT_CODE"
fi
echo "Done!"
""")
            os.chmod(wrapper_script, 0o755)

            # 4. Write submit files to the isolated submit directory
            submit_file = f"submit/submit_{job_name}.sub"
            with open(submit_file, "w") as f:
                  f.write(submit_template.format(
                  wrapper=wrapper_script,
                  job_name=job_name,
            ))

            os.system(f"condor_submit {submit_file}")