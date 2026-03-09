"""
Knowledge Base Auto-Learning System for Obsidian
Automatically extracts key entities from tasks and creates linked knowledge base entries
"""
import os
import re
from datetime import datetime
from pathlib import Path
import logging
import yaml


class KnowledgeBaseManager:
    """Manages the automatic creation and linking of knowledge base entries"""

    def __init__(self):
        self.logger = self._setup_logger()
        self.vault_kb_dir = Path("Obsidian_Vault/Knowledge_Base")
        self.vault_kb_dir.mkdir(parents=True, exist_ok=True)

        # Simple, precise entity extraction patterns
        self.patterns = {
            'email': r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b',
            'platform': r'\b(WhatsApp|LinkedIn|Email|Twitter|Facebook|Instagram|Slack|Zoom|Teams|Discord|TikTok|YouTube)\b',
            'payment_source': r'\b(PayPal|Stripe|Bank Transfer|Wire Transfer|ACH|Credit Card|Debit Card|Cash|Check|Venmo|Square|Apple Pay|Google Pay)\b',
        }

    def _setup_logger(self):
        """Setup logging for knowledge base system"""
        logger = logging.getLogger("KnowledgeBase")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.FileHandler("Logs/knowledge_base.log")
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger

    def extract_entities(self, text_content):
        """Extract key entities from text content"""
        entities = {
            'emails': set(),
            'client_names': set(),
            'platforms': set(),
            'payment_sources': set(),
            'companies': set(),
            'people': set()
        }

        # Find email addresses
        email_matches = re.findall(self.patterns['email'], text_content, re.IGNORECASE)
        for match in email_matches:
            if match.strip():
                entities['emails'].add(match.strip().lower())

        # Find platforms
        platform_matches = re.findall(self.patterns['platform'], text_content, re.IGNORECASE)
        for match in platform_matches:
            if isinstance(match, tuple):
                actual_match = next((item for item in match if item), '')
            else:
                actual_match = match
            if actual_match.strip():
                entities['platforms'].add(actual_match.strip())

        # Find payment sources
        payment_matches = re.findall(self.patterns['payment_source'], text_content, re.IGNORECASE)
        for match in payment_matches:
            if isinstance(match, tuple):
                actual_match = next((item for item in match if item), '')
            else:
                actual_match = match
            if actual_match.strip():
                entities['payment_sources'].add(actual_match.strip())

        # Extract potential client names and companies from emails
        for email in entities['emails']:
            # Extract domain as potential client name
            domain = email.split('@')[1]
            if '.' in domain:
                client_name = domain.split('.')[0].title()
                if len(client_name) > 2:  # Only add if it looks like a real name
                    entities['client_names'].add(client_name)

        # Extract other entities by looking for capitalized proper nouns in context
        words = text_content.split()
        capitalized_words = []
        for i, word in enumerate(words):
            clean_word = re.sub(r'[^\w]', '', word)  # Remove punctuation
            if clean_word and clean_word[0].isupper() and len(clean_word) > 2:
                # Check if this word appears after client/customer keywords
                if i > 0:
                    prev_word = words[i-1].lower()
                    if prev_word in ['client', 'customer', 'recipient', 'to:', 'from:']:
                        entities['client_names'].add(clean_word)

        # Extract capitalized word pairs that look like names
        for i in range(len(words) - 1):
            word1 = re.sub(r'[^\w]', '', words[i])
            word2 = re.sub(r'[^\w]', '', words[i + 1])
            if (word1 and word1[0].isupper() and len(word1) > 2 and
                word2 and word2[0].isupper() and len(word2) > 2):
                potential_name = f"{word1} {word2}"
                # Check if it appears in a context that suggests a person
                context = ' '.join(words[max(0, i-3):i+4]).lower()
                if any(keyword in context for keyword in ['from', 'to', 'with', 'will', 'contact', 'person']):
                    entities['people'].add(potential_name)

        return entities

    def create_kb_entry(self, entity_name, entity_type, source_info=None):
        """Create a knowledge base entry for an entity"""
        # Sanitize the entity name to be a valid filename
        sanitized_name = re.sub(r'[<>:"/\\|?*]', '_', entity_name)

        # Create filename
        filename = f"{sanitized_name}.md"
        file_path = self.vault_kb_dir / filename

        # Create the knowledge base entry content
        content = f"""# {entity_name}

**Type:** {entity_type}
**Created:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Description
Information about {entity_name} in the context of our operations.

## References
"""

        # Add source information if provided
        if source_info:
            content += f"\n- **First Mentioned:** {source_info.get('first_mentioned', 'N/A')}\n"
            content += f"- **Task:** {source_info.get('task_id', 'N/A')}\n"

        content += "\n## Related Entities\n"

        # Add placeholder for related entities that will link to this
        content += "\n## Backlinks\n\nThis page is linked from:\n\n"

        # Write the content to file
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        self.logger.info(f"Created knowledge base entry: {filename}")
        return file_path

    def update_task_with_links(self, task_note_path, entities):
        """Update an existing task note with links to related entities"""
        if not task_note_path.exists():
            return

        # Read current task note content
        with open(task_note_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Insert entity links in a new "Knowledge Base References" section
        kb_links = self._generate_kb_links(entities)

        if kb_links.strip():
            # Add the knowledge base section if it doesn't exist
            if "## Knowledge Base References" not in content:
                content += f"\n\n## Knowledge Base References\n{kb_links}"
            else:
                # Replace existing Knowledge Base References section
                import re
                pattern = r'## Knowledge Base References.*?(?=\n## |\Z)'
                content = re.sub(pattern, f'## Knowledge Base References\n{kb_links}', content, flags=re.DOTALL)

        # Write updated content back to file
        with open(task_note_path, 'w', encoding='utf-8') as f:
            f.write(content)

    def _generate_kb_links(self, entities):
        """Generate Obsidian-style links for entities"""
        links = []

        for entity_type, entity_list in entities.items():
            if entity_list:
                for entity in entity_list:
                    # Create Obsidian link
                    link = f"[[{entity}]]"
                    links.append(f"- {entity_type.replace('_', ' ').title()}: {link}")

        return '\n'.join(links)

    def link_related_entities(self, entities):
        """Link related entities by updating their backlink sections"""
        for entity_type, entity_list in entities.items():
            if entity_list:
                for entity in entity_list:
                    entity_file = self.vault_kb_dir / f"{entity}.md"
                    if entity_file.exists():
                        # Read the current entity file
                        with open(entity_file, 'r', encoding='utf-8') as f:
                            content = f.read()

                        # Update the Backlinks section
                        backlink_section = f"\n## Backlinks\n\nThis page is referenced in other tasks.\n"

                        # Write updated content back to file
                        with open(entity_file, 'w', encoding='utf-8') as f:
                            f.write(content)

    def process_task_content(self, task_id, content, domain):
        """Process task content to extract entities and update knowledge base"""
        try:
            # Extract entities from content
            entities = self.extract_entities(content)

            # Create knowledge base entries for new entities
            for entity_type, entity_list in entities.items():
                for entity in entity_list:
                    entity_file = self.vault_kb_dir / f"{entity}.md"

                    # Create the entry if it doesn't exist
                    if not entity_file.exists():
                        source_info = {
                            'first_mentioned': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            'task_id': task_id,
                            'domain': domain
                        }
                        self.create_kb_entry(entity, entity_type, source_info)

            # Link related entities
            self.link_related_entities(entities)

            # Return entities for potential use in task note updates
            return entities
        except Exception as e:
            self.logger.error(f"Error processing task content for knowledge base: {e}")
            return {}

    def get_entity_file_path(self, entity_name):
        """Get the file path for an entity"""
        sanitized_name = re.sub(r'[<>:"/\\|?*]', '_', entity_name)
        return self.vault_kb_dir / f"{sanitized_name}.md"

    def add_backlink_to_entity(self, entity_name, source_task_note):
        """Add a backlink reference from a task to an entity"""
        entity_file = self.get_entity_file_path(entity_name)
        if not entity_file.exists():
            return

        # Read current entity content
        with open(entity_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Find the backlinks section and add the reference
        if "## Backlinks" in content:
            # Insert the backlink reference
            backlink_text = f"[[{source_task_note.stem}]]"  # Link to the task note
            # Add to the end of backlinks section
            backlinks_section_start = content.find("## Backlinks")
            if backlinks_section_start != -1:
                # Find the end of the backlinks section
                next_section_start = content.find("\n## ", backlinks_section_start + 1)
                if next_section_start == -1:
                    next_section_start = len(content)

                backlinks_section = content[backlinks_section_start:next_section_start]
                # Check if this backlink already exists
                if backlink_text not in backlinks_section:
                    # Add the new backlink
                    updated_backlinks = backlinks_section + f"\n- From: {backlink_text}"
                    content = content[:backlinks_section_start] + updated_backlinks + content[next_section_start:]
                else:
                    # Backlink already exists, no need to update
                    return
        else:
            # Create backlinks section
            content += f"\n\n## Backlinks\n\n- From: [[{source_task_note.stem}]]"

        # Write updated content back to file
        with open(entity_file, 'w', encoding='utf-8') as f:
            f.write(content)

    def link_all_entities_in_task(self, task_note_path, entities):
        """Link all entities found in a task to their respective knowledge base entries"""
        for entity_type, entity_list in entities.items():
            for entity in entity_list:
                # Add backlink from the entity to this task
                self.add_backlink_to_entity(entity, task_note_path)


# Global instance for easy access
knowledge_base_manager = KnowledgeBaseManager()


def process_task_for_knowledge_base(task_id, content, task_note_path, domain):
    """Process a task for knowledge base extraction and linking"""
    global knowledge_base_manager
    if knowledge_base_manager:
        # Process the content to extract entities
        entities = knowledge_base_manager.process_task_content(task_id, content, domain)

        # Update the task note with links to entities
        knowledge_base_manager.update_task_with_links(task_note_path, entities)

        # Link all entities back to this task
        knowledge_base_manager.link_all_entities_in_task(task_note_path, entities)

        return entities

    return {}


if __name__ == "__main__":
    print("Knowledge Base Manager Test")

    # Test the knowledge base manager
    kb_manager = KnowledgeBaseManager()

    test_content = """
    Please send an email to john.doe@acme.com regarding the quarterly report.
    The client Acme Corporation wants to discuss their account with Jane Smith.
    Process payment via PayPal for the services rendered.
    Schedule a LinkedIn post about our new features.
    Contact the client Acme via WhatsApp for urgent updates.
    """

    entities = kb_manager.extract_entities(test_content)
    print("Extracted entities:")
    for entity_type, entity_list in entities.items():
        if entity_list:
            print(f"  {entity_type}: {list(entity_list)}")

    # Create KB entries for these entities
    for entity_type, entity_list in entities.items():
        for entity in entity_list:
            print(f"Creating KB entry for: {entity} ({entity_type})")
            kb_manager.create_kb_entry(entity, entity_type)

    print(f"\nKnowledge base entries created in: {kb_manager.vault_kb_dir}")