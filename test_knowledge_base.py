import sys
import os
from datetime import datetime
sys.path.insert(0, os.path.dirname(__file__))

from knowledge_base import KnowledgeBaseManager
from cloud_main import create_obsidian_task_note
from pathlib import Path

print("Testing Knowledge Base functionality...")

# Create knowledge base manager
kb_manager = KnowledgeBaseManager()

# Test content with various entities
test_content = """
Please send an email to john.doe@acme.com regarding the quarterly report.
The client Acme Corporation wants to discuss their account with Jane Smith.
Process payment via PayPal for the services rendered to Acme.
Schedule a LinkedIn post about our new features for Acme Corporation.
Contact the client Acme via WhatsApp for urgent updates about the PayPal transaction.
Jane Smith from Acme Corporation will be the main contact.
"""

print(f"\nExtracting entities from content:")
print(test_content)

entities = kb_manager.extract_entities(test_content)
print(f"\nExtracted entities:")
for entity_type, entity_list in entities.items():
    if entity_list:
        print(f"  {entity_type}: {list(entity_list)}")

# Test creating a task note with knowledge base integration
print(f"\nCreating task note with KB integration...")
task_id = "test_kb_task"
task_type = "email"
domain = "email"

# Create the task note which should trigger KB processing
task_note_path = create_obsidian_task_note(task_id, task_type, test_content, domain)

if task_note_path:
    print(f"Task note created: {task_note_path}")

    # Read the task note to see if KB references were added
    with open(task_note_path, 'r', encoding='utf-8') as f:
        task_content = f.read()

    print(f"\nTask note content includes KB references:")
    # Look for the KB references section
    kb_section_start = task_content.find("## Knowledge Base References")
    if kb_section_start != -1:
        kb_section = task_content[kb_section_start:]
        print(kb_section[:500])  # Print first 500 chars of KB section
    else:
        print("Knowledge Base References section not found")
        print("Full task content:")
        print(task_content)

    # Check if knowledge base entries were created
    print(f"\nChecking for created knowledge base entries:")
    kb_dir = Path("Obsidian_Vault/Knowledge_Base")
    kb_files = list(kb_dir.glob("*.md"))

    print(f"Found {len(kb_files)} knowledge base files:")
    for kb_file in kb_files:
        print(f"  - {kb_file.name}")

        # Show content of each file
        with open(kb_file, 'r', encoding='utf-8') as f:
            kb_content = f.read()
        print(f"    Content preview: {kb_content[:200]}...")

        # Clean up test files
        kb_file.unlink()

    # Clean up task note
    task_note_path.unlink()
    print(f"\nTest completed. Files cleaned up.")
else:
    print("Failed to create task note")

print("Knowledge base test completed!")