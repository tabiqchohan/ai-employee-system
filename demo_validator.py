#!/usr/bin/env python3
"""
Validator for Platinum Tier Demo Scenario
Checks that all components are ready for demo execution
"""

import os
import sys
from pathlib import Path
import importlib.util

def validate_system_components():
    """Validate that all required system components exist and are accessible"""
    print("Validating Platinum Tier System Components...")
    print("-" * 50)

    validation_results = {}

    # Check core Python modules
    core_modules = ['cloud_main', 'local_main', 'mcp_client', 'odoo_mcp_client', 'process_manager', 'recovery_system']
    print("\n1. Checking Core Modules:")
    for module_name in core_modules:
        try:
            if module_name == 'cloud_main':
                spec = importlib.util.spec_from_file_location(module_name, "cloud_main.py")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
            elif module_name == 'local_main':
                spec = importlib.util.spec_from_file_location(module_name, "local_main.py")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
            else:
                __import__(module_name)
            print(f"   + {module_name}.py - Available")
            validation_results[f"module_{module_name}"] = True
        except ImportError as e:
            print(f"   - {module_name}.py - Error: {e}")
            validation_results[f"module_{module_name}"] = False
        except Exception as e:
            print(f"   - {module_name}.py - Error: {e}")
            validation_results[f"module_{module_name}"] = False

    # Check required directories
    required_dirs = [
        "Needs_Action",
        "Needs_Action/email",
        "Needs_Action/social",
        "Needs_Action/accounting",
        "Needs_Action/whatsapp",
        "Needs_Action/payment",
        "Pending_Approval",
        "Pending_Approval/email",
        "Pending_Approval/social",
        "Pending_Approval/accounting",
        "Pending_Approval/whatsapp",
        "Pending_Approval/payment",
        "In_Progress",
        "In_Progress/cloud",
        "In_Progress/local",
        "Plans",
        "Plans/email",
        "Plans/social",
        "Plans/accounting",
        "Plans/whatsapp",
        "Plans/payment",
        "Updates",
        "Done",
        "Logs",
        "Vault_Sync"
    ]

    print("\n2. Checking Required Directories:")
    for dir_path in required_dirs:
        path = Path(dir_path)
        if path.exists():
            print(f"   + {dir_path}/ - Exists")
            validation_results[f"dir_{dir_path}"] = True
        else:
            print(f"   - {dir_path}/ - Missing")
            validation_results[f"dir_{dir_path}"] = False

    # Check demo files
    demo_files = [
        "demo_scenario.py",
        "execute_demo.py",
        "demo_validator.py",
        "DEMO_SCENARIO_PLAN.md"
    ]

    print("\n3. Checking Demo Files:")
    for file_name in demo_files:
        if Path(file_name).exists():
            print(f"   + {file_name} - Exists")
            validation_results[f"demo_{file_name}"] = True
        else:
            print(f"   - {file_name} - Missing")
            validation_results[f"demo_{file_name}"] = False

    # Check config and service files
    config_files = [
        "recovery_config.py",
        "start_recovery_system.py",
        "ai-employee-recovery.service"
    ]

    print("\n4. Checking Configuration Files:")
    for file_name in config_files:
        if Path(file_name).exists():
            print(f"   + {file_name} - Exists")
            validation_results[f"config_{file_name}"] = True
        else:
            print(f"   - {file_name} - Missing")
            validation_results[f"config_{file_name}"] = False

    # Check monitoring components
    monitoring_files = [
        "monitor_dashboard.py",
        "RECOVERY_SYSTEM_GUIDE.md",
        "RECOVERY_SYSTEM_ARCHITECTURE.md"
    ]

    print("\n5. Checking Monitoring Components:")
    for file_name in monitoring_files:
        if Path(file_name).exists():
            print(f"   + {file_name} - Exists")
            validation_results[f"monitor_{file_name}"] = True
        else:
            print(f"   - {file_name} - Missing")
            validation_results[f"monitor_{file_name}"] = False

    # Calculate overall validation result
    total_checks = len(validation_results)
    passed_checks = sum(1 for result in validation_results.values() if result)
    failed_checks = total_checks - passed_checks

    print("\n" + "="*50)
    print("VALIDATION SUMMARY:")
    print(f"Total Checks: {total_checks}")
    print(f"Passed: {passed_checks}")
    print(f"Failed: {failed_checks}")
    print(f"Success Rate: {passed_checks/total_checks*100:.1f}%" if total_checks > 0 else "0%")

    if failed_checks == 0:
        print("\n+ ALL SYSTEM COMPONENTS VALIDATED SUCCESSFULLY!")
        print("+ Ready to execute Platinum Tier demo scenario")
        overall_success = True
    else:
        print(f"\n- {failed_checks} components failed validation")
        print("- Please resolve issues before running demo")
        overall_success = False

    print("="*50)

    # Show failed components
    if failed_checks > 0:
        print("\nFAILED COMPONENTS:")
        for component, result in validation_results.items():
            if not result:
                print(f"  - {component}")

    return overall_success, validation_results

def main():
    print("PLATINUM TIER DEMO VALIDATOR")
    print("="*50)

    success, results = validate_system_components()

    if success:
        print(f"\n+ System ready! Run: python execute_demo.py")
    else:
        print(f"\n- System not ready. Address validation failures first.")

    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)