import subprocess


def get_secret(cmd: str):
    return subprocess.check_output(cmd.split(" ")).decode("ascii").strip()
