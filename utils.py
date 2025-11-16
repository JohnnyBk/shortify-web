import subprocess, os

def ensure_dir(d):
    if not os.path.exists(d):
        os.makedirs(d)

def run_cmd(cmd):
    print("RUN:", " ".join(cmd) if isinstance(cmd, list) else cmd)
    subprocess.run(cmd, shell=isinstance(cmd, str), check=True)
