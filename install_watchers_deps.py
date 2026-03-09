"""
Script to install required dependencies for watchers
"""
import subprocess
import sys
import os

def install_requirements():
    """Install the required packages for watchers"""
    requirements_file = "watchers/requirements.txt"

    if os.path.exists(requirements_file):
        print(f"Installing packages from {requirements_file}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", requirements_file])
            print("Successfully installed watcher dependencies!")
        except subprocess.CalledProcessError as e:
            print(f"Error installing requirements: {e}")
            return False
    else:
        print(f"Requirements file {requirements_file} not found!")
        return False

    return True

if __name__ == "__main__":
    install_requirements()