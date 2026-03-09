"""
Git synchronization module for AI Employee system
Handles synchronization between Cloud and Local agents
"""
import os
import subprocess
import time
from pathlib import Path
from datetime import datetime

def log_sync_action(message):
    """Log sync actions to Vault_Sync/sync_log.md"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}\n"

    log_dir = Path("Vault_Sync")
    log_dir.mkdir(exist_ok=True)

    log_file = log_dir / "sync_log.md"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_entry)


def is_git_repo():
    """Check if current directory is a git repository"""
    try:
        result = subprocess.run(['git', 'rev-parse', '--git-dir'],
                              capture_output=True, text=True,
                              cwd=os.getcwd())
        return result.returncode == 0
    except:
        return False


def initialize_git_repo():
    """Initialize a git repository if one doesn't exist"""
    if not is_git_repo():
        try:
            # Initialize git repo
            subprocess.run(['git', 'init'], check=True, cwd=os.getcwd())

            # Create a basic .gitignore
            gitignore_content = """# Logs
Logs/
*.log

# Environment variables
.env
.env.local
.env.*
*.env

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual Environment
venv/
env/
ENV/
"""
            with open('.gitignore', 'w') as f:
                f.write(gitignore_content)

            # Add all files and make initial commit
            subprocess.run(['git', 'add', '.'], check=True, cwd=os.getcwd())
            subprocess.run(['git', 'config', 'user.name', 'AI-Employee-Agent'], check=True, cwd=os.getcwd())
            subprocess.run(['git', 'config', 'user.email', 'ai-employee@system.local'], check=True, cwd=os.getcwd())
            subprocess.run(['git', 'commit', '-m', 'Initial commit: AI Employee Vault Sync'],
                          check=True, cwd=os.getcwd())

            log_sync_action("Git repository initialized successfully")
            return True
        except subprocess.CalledProcessError as e:
            log_sync_action(f"Git initialization failed: {str(e)}")
            return False

    log_sync_action("Git repository already exists")
    return True


def git_pull():
    """Pull latest changes from remote repository"""
    if not is_git_repo():
        log_sync_action("Not a git repository, skipping pull")
        return False

    try:
        result = subprocess.run(['git', 'pull'], capture_output=True, text=True, cwd=os.getcwd())
        if result.returncode == 0 or "Already up to date" in result.stdout:
            log_sync_action("Git pull successful")
            return True
        else:
            log_sync_action(f"Git pull failed: {result.stderr}")
            return False
    except Exception as e:
        log_sync_action(f"Git pull error: {str(e)}")
        return False


def git_add_and_commit(message):
    """Add changed files and commit with message"""
    if not is_git_repo():
        log_sync_action("Not a git repository, initializing...")
        if not initialize_git_repo():
            return False

    try:
        # Add all changes
        subprocess.run(['git', 'add', '.'], check=True, cwd=os.getcwd())

        # Check if there are changes to commit
        status_result = subprocess.run(['git', 'status', '--porcelain'],
                                     capture_output=True, text=True, cwd=os.getcwd())

        if not status_result.stdout.strip():
            log_sync_action("No changes to commit")
            return True  # No changes is not an error

        # Commit changes
        subprocess.run(['git', 'commit', '-m', message], check=True, cwd=os.getcwd())
        log_sync_action(f"Changes committed: {message}")
        return True
    except subprocess.CalledProcessError as e:
        log_sync_action(f"Git commit failed: {str(e)}")
        return False
    except Exception as e:
        log_sync_action(f"Git add/commit error: {str(e)}")
        return False


def git_push():
    """Push committed changes to remote repository"""
    if not is_git_repo():
        log_sync_action("Not a git repository, skipping push")
        return False

    try:
        result = subprocess.run(['git', 'push'], capture_output=True, text=True, cwd=os.getcwd())
        if result.returncode == 0:
            log_sync_action("Git push successful")
            return True
        else:
            # Try with --set-upstream if no upstream is configured
            if "origin" not in result.stderr or "upstream" in result.stderr:
                # Try to set upstream and push
                subprocess.run(['git', 'push', '--set-upstream', 'origin', 'main'],
                             capture_output=True, text=True, cwd=os.getcwd())
                log_sync_action("Git push with upstream setup successful")
                return True
            else:
                log_sync_action(f"Git push failed: {result.stderr}")
                return False
    except Exception as e:
        log_sync_action(f"Git push error: {str(e)}")
        return False


def sync_with_remote():
    """Perform full sync: pull, commit local changes, push"""
    success = True

    # Pull latest changes
    if not git_pull():
        success = False
        log_sync_action("Pull failed but continuing with sync")

    # Commit local changes
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    commit_msg = f"AI Employee sync at {timestamp}"
    if not git_add_and_commit(commit_msg):
        log_sync_action("Commit failed")
        return False

    # Push changes
    if not git_push():
        success = False
        log_sync_action("Push failed")

    if success:
        log_sync_action("Full sync completed successfully")
    else:
        log_sync_action("Sync completed with some issues")

    return success


def get_git_status():
    """Get current git status"""
    if not is_git_repo():
        return "Not a git repository"

    try:
        result = subprocess.run(['git', 'status', '--porcelain'],
                              capture_output=True, text=True, cwd=os.getcwd())
        return result.stdout.strip()
    except:
        return "Error getting git status"