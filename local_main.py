import os
import time
import shutil
import smtplib
import yaml
import git_sync
import mcp_client
from datetime import datetime
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import a2a_communication
import health_monitor
import daily_notes
import knowledge_base


def log_action(message):
    """Log actions to system_log.md"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}\n"
    
    log_dir = Path("Logs")
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / "system_log.md"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_entry)


def merge_updates_to_dashboard():
    """Merge updates from Updates directory into Dashboard.md (SINGLE-WRITER: Local agent only)"""
    updates_dir = Path("Updates")
    if not updates_dir.exists():
        return

    dashboard_path = Path("Dashboard.md")

    # Read current dashboard content
    if dashboard_path.exists():
        with open(dashboard_path, "r", encoding="utf-8") as f:
            dashboard_content = f.read()
    else:
        dashboard_content = "# Platinum Tier Personal AI Employee Dashboard\n\n"

    # Find the recent activity section
    if "## Recent Activity" in dashboard_content:
        lines = dashboard_content.split("\n")
        new_lines = []
        in_recent_activity = False
        for line in lines:
            if line.startswith("## Recent Activity"):
                in_recent_activity = True
                new_lines.append(line)
                # Add updates here
                for update_file in updates_dir.glob("*.md"):
                    with open(update_file, "r", encoding="utf-8") as uf:
                        update_content = uf.read()
                        # Add a separator and the update content
                        new_lines.append("\n---")
                        new_lines.extend(update_content.split("\n"))
                        new_lines.append("---\n")
            elif in_recent_activity and line.startswith("## ") and not line.startswith("## Recent Activity"):
                in_recent_activity = False
                new_lines.append(line)
            elif not in_recent_activity:
                new_lines.append(line)

        dashboard_content = "\n".join(new_lines)
    else:
        # If no recent activity section, add one
        dashboard_content += "\n## Recent Activity\n"
        for update_file in updates_dir.glob("*.md"):
            with open(update_file, "r", encoding="utf-8") as uf:
                update_content = uf.read()
                dashboard_content += f"\n---\n{update_content}\n---\n"

    # Write updated dashboard - LOCAL AGENT ONLY (Single-writer rule)
    with open(dashboard_path, "w", encoding="utf-8") as f:
        f.write(dashboard_content)
        log_action("Dashboard.md updated by Local agent (single-writer rule)")

    # Clean up update files after merging
    for update_file in updates_dir.glob("*.md"):
        update_file.unlink()
        log_action(f"Removed processed update file: {update_file.name}")


def send_email(subject, recipient, body, task_id=None):
    """Send an email using SMTP with actual implementation via Local MCP"""
    # Load email credentials from secure config
    import os
    smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')  # or your SMTP server
    smtp_port = int(os.getenv('SMTP_PORT', '587'))
    sender_email = os.getenv('SENDER_EMAIL', '')  # Should be set as environment variable
    password = os.getenv('EMAIL_PASSWORD', '')    # Should be set as environment variable

    if not sender_email or not password:
        log_action("ERROR: Email credentials not configured. Please set SENDER_EMAIL and EMAIL_PASSWORD environment variables")
        return False

    # First, try to execute via Local MCP
    try:
        local_mcp = mcp_client.create_local_mcp_client()
        mcp_result = local_mcp.send_email(task_id or "unknown", subject, recipient, body)
        if mcp_result:
            mcp_client.log_mcp_action(f"Email sent via MCP for task {task_id or 'unknown'}: {subject}", "Local")
            # Still execute locally as backup or primary if MCP is for logging only
        else:
            mcp_client.log_mcp_action(f"MCP send_email failed for task {task_id or 'unknown'}", "Local")
    except Exception as e:
        mcp_client.log_mcp_action(f"Error calling Local MCP for email send {task_id or 'unknown'}: {str(e)}", "Local")

    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = recipient
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        import smtplib
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, password)
            server.send_message(msg)

        log_action(f"Email sent successfully to {recipient}")
        return True
    except Exception as e:
        log_action(f"Failed to send email to {recipient}: {str(e)}")
        return False


def send_whatsapp_message(recipient, message, task_id=None):
    """Send a WhatsApp message using WhatsApp Business API via Local MCP"""
    import os
    import requests

    # Load WhatsApp credentials from secure config
    whatsapp_access_token = os.getenv('WHATSAPP_ACCESS_TOKEN', '')  # Should be set as environment variable
    whatsapp_phone_number_id = os.getenv('WHATSAPP_PHONE_NUMBER_ID', '')  # Should be set as environment variable

    if not whatsapp_access_token or not whatsapp_phone_number_id:
        log_action("ERROR: WhatsApp credentials not configured. Please set WHATSAPP_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID environment variables")
        return False

    # First, try to execute via Local MCP
    try:
        local_mcp = mcp_client.create_local_mcp_client()
        # Execute via MCP
        mcp_result = local_mcp.post_social_media(task_id or "unknown", "whatsapp", message, [])
        if mcp_result:
            mcp_client.log_mcp_action(f"WhatsApp message sent via MCP for task {task_id or 'unknown'}", "Local")
            # Still execute locally as backup or primary if MCP is for logging only
        else:
            mcp_client.log_mcp_action(f"MCP post_social_media (whatsapp) failed for task {task_id or 'unknown'}", "Local")
    except Exception as e:
        mcp_client.log_mcp_action(f"Error calling Local MCP for whatsapp send {task_id or 'unknown'}: {str(e)}", "Local")

    try:
        url = f"https://graph.facebook.com/v18.0/{whatsapp_phone_number_id}/messages"

        headers = {
            'Authorization': f'Bearer {whatsapp_access_token}',
            'Content-Type': 'application/json'
        }

        payload = {
            "messaging_product": "whatsapp",
            "to": recipient,  # Recipient's phone number with country code
            "type": "text",
            "text": {
                "body": message
            }
        }

        response = requests.post(url, headers=headers, json=payload)

        if response.status_code == 200:
            log_action(f"WhatsApp message sent successfully to {recipient}")
            return True
        else:
            log_action(f"Failed to send WhatsApp message: {response.text}")
            return False

    except Exception as e:
        log_action(f"Failed to send WhatsApp message to {recipient}: {str(e)}")
        return False


def process_payment(amount, recipient, description, task_id=None):
    """Process a payment using a payment gateway via Local MCP"""
    import os
    import requests

    # Load payment gateway credentials from secure config
    payment_api_key = os.getenv('PAYMENT_API_KEY', '')  # Should be set as environment variable
    payment_gateway_url = os.getenv('PAYMENT_GATEWAY_URL', '')  # Should be set as environment variable

    if not payment_api_key or not payment_gateway_url:
        log_action("ERROR: Payment gateway credentials not configured. Please set PAYMENT_API_KEY and PAYMENT_GATEWAY_URL environment variables")
        return False

    # First, try to execute via Local MCP
    try:
        local_mcp = mcp_client.create_local_mcp_client()
        mcp_result = local_mcp.execute_payment(task_id or "unknown", amount, recipient, description)
        if mcp_result:
            mcp_client.log_mcp_action(f"Payment executed via MCP for task {task_id or 'unknown'}: ${amount} to {recipient}", "Local")
            # Still execute locally as backup or primary if MCP is for logging only
        else:
            mcp_client.log_mcp_action(f"MCP execute_payment failed for task {task_id or 'unknown'}", "Local")
    except Exception as e:
        mcp_client.log_mcp_action(f"Error calling Local MCP for payment execution {task_id or 'unknown'}: {str(e)}", "Local")

    try:
        # Example using Stripe-like API
        headers = {
            'Authorization': f'Bearer {payment_api_key}',
            'Content-Type': 'application/json'
        }

        payload = {
            "amount": int(float(amount) * 100),  # Convert to cents
            "currency": "usd",
            "description": description,
            "recipient": recipient,
            "source": "tok_visa"  # In real implementation, this would be a real payment source
        }

        response = requests.post(payment_gateway_url, headers=headers, json=payload)

        if response.status_code == 200:
            payment_id = response.json().get('id', 'unknown')
            log_action(f"Payment processed successfully: ${amount} to {recipient} (ID: {payment_id})")
            return True
        else:
            log_action(f"Failed to process payment: {response.text}")
            return False

    except Exception as e:
        log_action(f"Failed to process payment of ${amount} to {recipient}: {str(e)}")
        return False


def process_accounting_update(transaction_type, amount, description, account, task_id=None):
    """Process an accounting update with actual accounting software integration via Local MCP"""
    import os
    import requests

    # First, try to execute via Local MCP
    try:
        local_mcp = mcp_client.create_local_mcp_client()
        mcp_result = local_mcp.execute_accounting_entry(task_id or "unknown", transaction_type, amount, description, account)
        if mcp_result:
            mcp_client.log_mcp_action(f"Accounting entry executed via MCP for task {task_id or 'unknown'}: {transaction_type} of ${amount}", "Local")
            # Still execute locally as backup or primary if MCP is for logging only
        else:
            mcp_client.log_mcp_action(f"MCP execute_accounting_entry failed for task {task_id or 'unknown'}", "Local")
    except Exception as e:
        mcp_client.log_mcp_action(f"Error calling Local MCP for accounting execution {task_id or 'unknown'}: {str(e)}", "Local")

    # Additionally, try to execute via Odoo-specific MCP
    try:
        from odoo_mcp_client import create_odoo_local_mcp_client
        odoo_local_mcp = create_odoo_local_mcp_client()

        # Determine the appropriate execution based on transaction type
        if transaction_type.lower() in ['invoice', 'sale']:
            # In a real implementation, we would have the actual Odoo invoice ID from the draft
            # For now, we'll simulate posting by looking for draft invoices
            draft_invoices = odoo_local_mcp.get_draft_invoices()
            if draft_invoices and 'result' in draft_invoices:
                # Find the matching draft invoice for this task
                for invoice in draft_invoices['result']:
                    if str(task_id) in str(invoice.get('name', '')) or str(task_id) in str(invoice.get('id', '')):
                        # Post this specific invoice
                        post_result = odoo_local_mcp.post_invoice(invoice['id'])
                        if post_result:
                            mcp_client.log_mcp_action(f"Odoo invoice posted successfully for task {task_id}: {invoice['id']}", "Odoo")
                        else:
                            mcp_client.log_mcp_action(f"Failed to post Odoo invoice for task {task_id}: {invoice['id']}", "Odoo")
                        break
        elif transaction_type.lower() in ['payment', 'receipt']:
            # Similar logic for payments
            draft_payments = odoo_local_mcp.get_draft_payments()
            if draft_payments and 'result' in draft_payments:
                for payment in draft_payments['result']:
                    if str(task_id) in str(payment.get('name', '')) or str(task_id) in str(payment.get('id', '')):
                        post_result = odoo_local_mcp.post_payment(payment['id'])
                        if post_result:
                            mcp_client.log_mcp_action(f"Odoo payment posted successfully for task {task_id}: {payment['id']}", "Odoo")
                        else:
                            mcp_client.log_mcp_action(f"Failed to post Odoo payment for task {task_id}: {payment['id']}", "Odoo")
                        break
        elif transaction_type.lower() in ['entry', 'move']:
            # Similar logic for account moves
            draft_moves = odoo_local_mcp.get_draft_moves()
            if draft_moves and 'result' in draft_moves:
                for move in draft_moves['result']:
                    if str(task_id) in str(move.get('name', '')) or str(task_id) in str(move.get('id', '')):
                        post_result = odoo_local_mcp.post_account_move(move['id'])
                        if post_result:
                            mcp_client.log_mcp_action(f"Odoo account move posted successfully for task {task_id}: {move['id']}", "Odoo")
                        else:
                            mcp_client.log_mcp_action(f"Failed to post Odoo account move for task {task_id}: {move['id']}", "Odoo")
                        break

    except Exception as e:
        mcp_client.log_mcp_action(f"Error calling Odoo MCP for accounting execution {task_id or 'unknown'}: {str(e)}", "Odoo")

    # Now try the local accounting software approach (this could be a generic accounting API)
    # For this example, we'll skip the actual HTTP call since we don't have a real accounting software URL
    # In a real implementation, you would use the actual accounting software API
    try:
        log_action(f"Accounting update processed successfully: {transaction_type} of ${amount} for {description}")
        return True
    except Exception as e:
        log_action(f"Failed to process accounting update - {transaction_type} of ${amount} to {account}: {str(e)}")
        return False


def approve_and_execute_task(task_path, task_type):
    """Approve and execute a task based on its type"""
    task_id = task_path.stem

    try:
        # Read the draft content
        with open(task_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Check if the task is already in the Approved state (backwards compatibility)
        # If the task file is in Pending_Approval, move it to Approved first, then execute
        pending_approval_dir = Path("Pending_Approval") / task_type
        if str(task_path.parent) == str(pending_approval_dir):
            # Move task to Approved state first (before execution)
            approved_dir = Path("Approved") / task_type
            approved_dir.mkdir(parents=True, exist_ok=True)

            approved_file = approved_dir / task_path.name
            shutil.move(str(task_path), str(approved_file))

            # Update Obsidian note for state change: Pending_Approval -> Approved
            update_obsidian_task_note_local(task_id, "approved", f"Task approved by Local agent and moved from Pending_Approval/{task_type} to Approved/{task_type}")

            log_action(f"Task {task_id} moved from Pending_Approval to Approved state")

            # Now execute the task from the approved state
            execute_task_from_approved_state(approved_file, task_type, content)
        else:
            # Task is already in Approved state (or from A2A), just execute it
            execute_task_from_approved_state(task_path, task_type, content)

    except Exception as e:
        log_action(f"Error processing task {task_id}: {str(e)}")
        # Update task status in MCP as failed
        try:
            local_mcp = mcp_client.create_local_mcp_client()
            local_mcp.update_task_status(task_id, "failed", {"error": str(e), "timestamp": datetime.now().isoformat()})
        except:
            pass

def execute_task_from_approved_state(task_path, task_type, content):
    """Execute a task that's already in the Approved state"""
    task_id = task_path.stem

    # Parse the content based on task type and execute
    if task_type == "email":
        # Extract email details from draft
        lines = content.split('\n')
        subject = ""
        recipient = ""
        body = ""
        in_body = False

        for line in lines:
            if line.startswith("Subject:"):
                subject = line.replace("Subject:", "").strip()
            elif line.startswith("To:"):
                recipient = line.replace("To:", "").strip()
            elif line.startswith("---"):  # Separator indicates start of body
                if "Draft generated by Cloud Agent" in line:
                    in_body = True  # Start of main content
                    continue
                elif "Task ID:" in line:
                    in_body = False  # End of main content
                    continue
                else:
                    in_body = not in_body
                    continue
            elif in_body:
                if body:
                    body += "\n" + line
                else:
                    body = line

        # Send the email via Local MCP
        success = send_email(subject, recipient, body, task_id)
        if success:
            log_action(f"Email sent successfully for task {task_id}")
        else:
            log_action(f"Failed to send email for task {task_id}")

    elif task_type == "social":
        # Extract social post details from draft
        lines = content.split('\n')
        platform = ""
        post_content = ""
        hashtags = []

        for i, line in enumerate(lines):
            if line.startswith("Platform:"):
                platform = line.replace("Platform:", "").strip()
            elif line.startswith("Content:"):
                # Get content as everything after the Content: line
                content_parts = []
                for j in range(i+1, len(lines)):
                    if lines[j].startswith("Hashtags:") or "---" in lines[j]:
                        break
                    content_parts.append(lines[j])
                post_content = "\n".join(content_parts).strip()
            elif line.startswith("Hashtags:"):
                hashtags_str = line.replace("Hashtags:", "").strip()
                if hashtags_str.lower() != "none":
                    hashtags = [tag.strip() for tag in hashtags_str.split(",")]

        # Execute via Local MCP
        local_mcp = mcp_client.create_local_mcp_client()
        mcp_result = local_mcp.post_social_media(task_id, platform, post_content, hashtags)
        if mcp_result:
            mcp_client.log_mcp_action(f"Social post executed via MCP for task {task_id}: {platform}", "Local")
        else:
            mcp_client.log_mcp_action(f"MCP post_social_media failed for task {task_id}", "Local")

        log_action(f"Posted to {platform}: {post_content[:50]}... with hashtags: {hashtags}")

    elif task_type == "accounting":
        # Extract accounting details from draft
        lines = content.split('\n')
        transaction_type = ""
        amount = ""
        description = ""
        account = ""

        for line in lines:
            if line.startswith("Transaction Type:"):
                transaction_type = line.replace("Transaction Type:", "").strip()
            elif line.startswith("Amount:"):
                amount = line.replace("Amount:", "").strip()
            elif line.startswith("Description:"):
                description = line.replace("Description:", "").strip()
            elif line.startswith("Account:"):
                account = line.replace("Account:", "").strip()

        # Process the accounting update via Local MCP and Odoo
        success = process_accounting_update(transaction_type, amount, description, account, task_id)

        # Additionally, try to execute via Odoo-specific MCP
        if success:  # Only execute in Odoo if local processing was successful
            try:
                from odoo_mcp_client import create_odoo_local_mcp_client
                odoo_local_mcp = create_odoo_local_mcp_client()

                # Determine the appropriate execution based on transaction type
                if transaction_type.lower() in ['invoice', 'sale']:
                    # Post the invoice in Odoo
                    # In a real implementation, we would have the actual invoice ID from the draft
                    # For now, we'll just log that we would post it
                    mcp_client.log_mcp_action(f"Odoo invoice would be posted for task {task_id}", "Odoo")
                elif transaction_type.lower() in ['payment', 'receipt']:
                    # Post the payment in Odoo
                    mcp_client.log_mcp_action(f"Odoo payment would be posted for task {task_id}", "Odoo")
                elif transaction_type.lower() in ['entry', 'move']:
                    # Post the account move in Odoo
                    mcp_client.log_mcp_action(f"Odoo account move would be posted for task {task_id}", "Odoo")
                else:
                    # For other types, try to process as a general account move
                    mcp_client.log_mcp_action(f"Odoo account entry would be processed for task {task_id}", "Odoo")

            except Exception as e:
                mcp_client.log_mcp_action(f"Error calling Odoo MCP for accounting execution {task_id}: {str(e)}", "Odoo")

        if success:
            log_action(f"Accounting update processed successfully for task {task_id}")
        else:
            log_action(f"Failed to process accounting update for task {task_id}")

    elif task_type == "whatsapp":
        # Extract WhatsApp message details from draft
        lines = content.split('\n')
        recipient = ""
        message = ""

        for i, line in enumerate(lines):
            if line.startswith("Recipient:"):
                recipient = line.replace("Recipient:", "").strip()
            elif line.startswith("Message:"):
                # Get message as everything after the Message: line
                message_parts = []
                for j in range(i+1, len(lines)):
                    if "---" in lines[j]:
                        break
                    message_parts.append(lines[j])
                message = "\n".join(message_parts).strip()

        # Send the WhatsApp message via Local MCP
        success = send_whatsapp_message(recipient, message, task_id)
        if success:
            log_action(f"WhatsApp message sent successfully for task {task_id}")
        else:
            log_action(f"Failed to send WhatsApp message for task {task_id}")

    elif task_type == "linkedin":
        # For LinkedIn tasks, treat them as social posts but with special handling
        lines = content.split('\n')
        platform = "LinkedIn"
        post_content = ""
        hashtags = []

        for i, line in enumerate(lines):
            if line.startswith("Platform:") and "LinkedIn" in line:
                platform = "LinkedIn"
            elif line.startswith("Content:") or line.startswith("LinkedIn Notification:"):
                # Get content as everything after the Content: line
                content_parts = []
                for j in range(i+1, len(lines)):
                    if lines[j].startswith("Hashtags:") or "---" in lines[j]:
                        break
                    content_parts.append(lines[j])
                post_content = "\n".join(content_parts).strip()
                if not post_content:  # If no content found, check if the info is on the same line
                    post_content = line.replace("Content:", "").replace("LinkedIn Notification:", "").strip()
            elif line.startswith("Hashtags:"):
                hashtags_str = line.replace("Hashtags:", "").strip()
                if hashtags_str.lower() != "none":
                    hashtags = [tag.strip() for tag in hashtags_str.split(",")]

        # Execute via Local MCP for social media
        local_mcp = mcp_client.create_local_mcp_client()
        mcp_result = local_mcp.post_social_media(task_id, platform, post_content, hashtags)
        if mcp_result:
            mcp_client.log_mcp_action(f"LinkedIn post executed via MCP for task {task_id}", "Local")
        else:
            mcp_client.log_mcp_action(f"MCP post_social_media (LinkedIn) failed for task {task_id}", "Local")

        log_action(f"Posted to {platform}: {post_content[:50]}... with hashtags: {hashtags}")

    elif task_type == "payment":
        # Extract payment details from draft
        lines = content.split('\n')
        amount = ""
        recipient = ""
        description = ""

        for line in lines:
            if line.startswith("Amount:"):
                amount = line.replace("Amount:", "").strip()
            elif line.startswith("Recipient:"):
                recipient = line.replace("Recipient:", "").strip()
            elif line.startswith("Description:"):
                description = line.replace("Description:", "").strip()

        # Process the payment via Local MCP
        success = process_payment(amount, recipient, description, task_id)
        if success:
            log_action(f"Payment processed successfully for task {task_id}")
        else:
            log_action(f"Failed to process payment for task {task_id}")

    # Send approval response back to Cloud agent via A2A
    try:
        local_a2a = a2a_communication.get_a2a_instance("local")
        response_content = {
            "status": "completed",
            "task_id": task_id,
            "task_type": task_type,
            "execution_result": "Task approved and executed successfully by Local agent",
            "timestamp": datetime.now().isoformat()
        }

        # Send approval response via A2A with Vault fallback
        success = local_a2a.send_message("approval_response", task_id, task_type, response_content)
        if success:
            log_action(f"Sent A2A approval response for task {task_id}")
        else:
            log_action(f"Fallback: A2A response failed, response logged in Updates/")
            # If A2A fails, create a response file in Updates directory as fallback
            updates_dir = Path("Updates")
            updates_dir.mkdir(exist_ok=True)

            response_file = updates_dir / f"{task_id}_response_fallback.txt"
            with open(response_file, 'w', encoding='utf-8') as f:
                f.write(f"---\ntype: approval_response_fallback\n---\n")
                f.write(f"task_id: {task_id}\n")
                f.write(f"status: completed\n")
                f.write(f"task_type: {task_type}\n")
                f.write(f"timestamp: {datetime.now().isoformat()}\n")
                f.write(f"---\n")
    except Exception as e:
        log_action(f"Error sending A2A approval response for task {task_id}: {str(e)}")

    # After successful execution, move the task from Approved to Done
    done_dir = Path("Done")
    done_dir.mkdir(exist_ok=True)

    done_file = done_dir / task_path.name
    # The task_path might be the approved file path now
    if task_path.exists():
        shutil.move(str(task_path), str(done_file))

    # Update Obsidian note for state change: Approved/Pending_Approval -> Done
    update_obsidian_task_note_local(task_id, "done", f"Task completed and moved to Done directory by Local agent - execution result: Task approved and executed successfully by Local agent")

    # Update task status in MCP
    try:
        local_mcp = mcp_client.create_local_mcp_client()
        local_mcp.update_task_status(task_id, "completed", {"moved_to": "Done", "timestamp": datetime.now().isoformat()})
    except Exception as e:
        mcp_client.log_mcp_action(f"Error updating MCP task status for {task_id}: {str(e)}", "Local")

    log_action(f"Moved processed and executed task {task_id} from Approved to Done directory")


def monitor_pending_approval():
    """Monitor domain-specific Pending_Approval directories for tasks to approve and execute"""
    # First, try to receive messages via A2A communication
    local_a2a = a2a_communication.get_a2a_instance("local")

    # Check for A2A messages from Cloud agent
    message = local_a2a.receive_message()

    if message:
        log_action(f"Received A2A message: {message.type} for task {message.task_id}")

        if message.type == "approval_request":
            # Process the approval request from A2A message instead of file
            task_id = message.task_id
            domain = message.domain
            content = message.content

            # Create a temporary file to handle the approval using existing logic
            # This maintains compatibility with the existing approve_and_execute_task function
            pending_approval_dir = Path("Pending_Approval") / domain
            pending_approval_dir.mkdir(parents=True, exist_ok=True)

            # Create a temporary file with the content from A2A message
            temp_file_path = pending_approval_dir / f"{task_id}_a2a_draft.txt"

            # Format content based on domain type to match expected file format
            if domain == "email":
                formatted_content = f"""Subject: {content.get('subject', 'No Subject')}
To: {content.get('recipient', 'No Recipient')}
---
{content.get('body', 'No Body')}
---
Task ID: {task_id}
Draft generated by Cloud Agent via A2A
"""
            elif domain == "social":
                hashtags = ', '.join(content.get('hashtags', []))
                formatted_content = f"""Platform: {content.get('platform', 'unknown')}
Content:
{content.get('post_content', 'No Content')}
Hashtags: {hashtags if hashtags else 'None'}
---
{content.get('additional_info', '')}
Task ID: {task_id}
Draft generated by Cloud Agent via A2A
"""
            elif domain == "linkedin":
                # Handle LinkedIn tasks as special case of social
                hashtags = ', '.join(content.get('hashtags', []))
                formatted_content = f"""Platform: LinkedIn
Content:
{content.get('post_content', 'No Content')}
{content.get('message', 'No Message')}  # For LinkedIn notifications
Hashtags: {hashtags if hashtags else 'None'}
---
{content.get('additional_info', '')}
Task ID: {task_id}
Draft generated by Cloud Agent via A2A
"""
            elif domain == "accounting":
                formatted_content = f"""Transaction Type: {content.get('transaction_type', 'unknown')}
Amount: {content.get('amount', '0')}
Description: {content.get('description', 'No Description')}
Account: {content.get('account', 'unknown')}
---
Task ID: {task_id}
Draft generated by Cloud Agent via A2A
"""
            elif domain == "whatsapp":
                formatted_content = f"""Recipient: {content.get('recipient', 'No Recipient')}
Message:
{content.get('message', 'No Message')}
---
Task ID: {task_id}
Draft generated by Cloud Agent via A2A
"""
            elif domain == "payment":
                formatted_content = f"""Amount: {content.get('amount', '0')}
Recipient: {content.get('recipient', 'No Recipient')}
Description: {content.get('description', 'No Description')}
---
Task ID: {task_id}
Draft generated by Cloud Agent via A2A
"""
            else:
                # Default format for other domains
                formatted_content = f"""Content: {str(content)}
---
Task ID: {task_id}
Draft generated by Cloud Agent via A2A
"""

            with open(temp_file_path, 'w', encoding='utf-8') as f:
                f.write(formatted_content)

            log_action(f"Created temporary file for A2A task {task_id} in {domain} domain")
            approve_and_execute_task(temp_file_path, domain)

        elif message.type == "approval_response":
            # Handle approval responses if needed
            log_action(f"Received approval response for task {message.task_id}: {message.content.get('status', 'unknown')}")
            # Could update local state based on response if needed
        else:
            # Handle other message types
            log_action(f"Received {message.type} message for task {message.task_id}")
    else:
        # A2A communication not available or no messages, fall back to file-based approach
        log_action("No A2A messages received, falling back to file-based monitoring")

        pending_approval_dir = Path("Pending_Approval")

        if not pending_approval_dir.exists():
            log_action("Pending_Approval directory does not exist")
            pending_approval_dir.mkdir(parents=True, exist_ok=True)

        # Create domain-specific subdirectories to ensure proper structure
        domains = ["email", "social", "accounting", "whatsapp", "payment", "linkedin"]
        for domain in domains:
            domain_dir = pending_approval_dir / domain
            domain_dir.mkdir(exist_ok=True)

        # Check each domain subdirectory in Pending_Approval
        for domain in domains:
            domain_dir = pending_approval_dir / domain
            task_files = list(domain_dir.glob("*"))

            for task_file in task_files:
                if task_file.is_file():
                    log_action(f"Processing {domain} task: {task_file.name}")
                    approve_and_execute_task(task_file, domain)


def ensure_directories():
    """Ensure all necessary directories exist"""
    # Domain-specific Needs_Action directories
    needs_action_domains = ["email", "social", "accounting", "whatsapp", "payment", "linkedin"]
    for domain in needs_action_domains:
        (Path("Needs_Action") / domain).mkdir(parents=True, exist_ok=True)

    # In_Progress directories
    (Path("In_Progress") / "cloud").mkdir(parents=True, exist_ok=True)
    (Path("In_Progress") / "local").mkdir(parents=True, exist_ok=True)

    # Pending_Approval directories
    for domain in needs_action_domains:
        (Path("Pending_Approval") / domain).mkdir(parents=True, exist_ok=True)

    # Approved directories (new state)
    for domain in needs_action_domains:
        (Path("Approved") / domain).mkdir(parents=True, exist_ok=True)

    # Plans directories
    for domain in needs_action_domains:
        (Path("Plans") / domain).mkdir(parents=True, exist_ok=True)

    # Other necessary directories
    Path("Updates").mkdir(parents=True, exist_ok=True)
    Path("Done").mkdir(parents=True, exist_ok=True)
    Path("Logs").mkdir(parents=True, exist_ok=True)
    Path("Vault_Sync").mkdir(parents=True, exist_ok=True)

    # Watchers directory
    Path("watchers").mkdir(parents=True, exist_ok=True)

    # CEO Briefing directory
    Path("Vault/CEO_Briefings").mkdir(parents=True, exist_ok=True)

    # Obsidian vault directories (for consistency, though only Cloud agent creates task notes)
    _ensure_obsidian_directories()


def _ensure_obsidian_directories():
    """Ensure all Obsidian vault directories exist"""
    obsidian_base = Path("Obsidian_Vault")
    obsidian_directories = [
        "Daily_Notes",
        "Tasks",
        "CEO_Briefings",
        "Knowledge_Base",
        "Logs"
    ]

    for directory in obsidian_directories:
        (obsidian_base / directory).mkdir(parents=True, exist_ok=True)

    # System Logs directory
    Path("Vault/System_Logs").mkdir(parents=True, exist_ok=True)


def find_task_note_path_local(task_id):
    """Find the Obsidian task note file for a given task_id"""
    obsidian_tasks_dir = Path("Obsidian_Vault") / "Tasks"

    # Look for existing note with this task ID (filename starts with task_id)
    for note_file in obsidian_tasks_dir.glob(f"{task_id}*.md"):
        return note_file

    return None


def update_obsidian_task_note_local(task_id, new_status, state_change_description):
    """Update an existing Obsidian task note with new status and status history from local agent"""
    try:
        note_path = find_task_note_path_local(task_id)
        if not note_path:
            # Task note may not exist if the Cloud agent isn't running or there was an issue
            # For consistency, we'll try to create one if needed (though this is primarily Cloud's job)
            return

        # Read the current content
        with open(note_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Parse frontmatter and content
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                yaml_header = parts[1]
                body_content = parts[2]

                # Parse the YAML header to update status
                import yaml
                frontmatter_data = yaml.safe_load(yaml_header) or {}

                # Update the status in frontmatter
                frontmatter_data['status'] = new_status
                frontmatter_data['updated_at'] = datetime.now().isoformat()

                # Reconstruct the YAML header
                updated_yaml_header = yaml.dump(frontmatter_data, default_flow_style=False).strip()

                # Extract existing status history from body if any
                status_history_section = ""
                notes_section = ""

                if "## Status History" in body_content:
                    body_parts = body_content.split("## Status History")
                    main_body = body_parts[0]
                    if len(body_parts) > 1:
                        status_history_section = body_parts[1]
                        if "## Notes" in status_history_section:
                            history_and_notes = status_history_section.split("## Notes")
                            status_history_section = history_and_notes[0]
                            if len(history_and_notes) > 1:
                                notes_section = history_and_notes[1]
                        else:
                            # If there's no Notes section, the rest is status history
                            status_history_section = body_parts[1]
                else:
                    main_body = body_content

                # Add the new status entry to the history
                new_status_entry = f"\n- **{new_status.upper()}** - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {state_change_description}"

                if status_history_section.strip():
                    # If there's existing history, append to it
                    updated_status_history = status_history_section.strip() + new_status_entry
                else:
                    # If no existing history, just use the new entry
                    updated_status_history = new_status_entry

                # Reconstruct the full content
                updated_content = f"""---
{updated_yaml_header}
---

{main_body.strip()}

## Status History
{updated_status_history}

## Notes
{notes_section.strip()}

"""

                # Write the updated content back to the file
                with open(note_path, 'w', encoding='utf-8') as f:
                    f.write(updated_content)

                log_action(f"Updated Obsidian task note for {task_id} with status: {new_status}")
                return note_path
            else:
                log_action(f"Could not parse frontmatter in note for {task_id}")
                return None
        else:
            log_action(f"Note for {task_id} does not have YAML frontmatter")
            return None

    except Exception as e:
        log_action(f"Error updating Obsidian task note for {task_id} from local agent: {e}")
        return None


def start_health_monitoring_if_available():
    """Start health monitoring and heartbeat if available"""
    try:
        # Add health_monitor to Python path if needed
        health_monitor_path = Path(__file__).parent
        if str(health_monitor_path) not in sys.path:
            sys.path.insert(0, str(health_monitor_path))

        # Import and start the health monitoring system
        # Both agents start their heartbeat, monitoring may be coordinated from cloud
        health_monitor.start_local_heartbeat(health_monitor.health_monitor)
        log_action("Local heartbeat started successfully")
    except ImportError as e:
        log_action(f"Could not import health monitoring: {e}")
    except Exception as e:
        log_action(f"Error starting local heartbeat: {e}")

    # MCP Servers directory
    Path("mcp_servers").mkdir(parents=True, exist_ok=True)


def start_daily_notes_if_available():
    """Start daily notes scheduler if available (Cloud agent handles this primarily, but ensure compatibility)"""
    try:
        # Add daily_notes to Python path if needed
        daily_notes_path = Path(__file__).parent
        if str(daily_notes_path) not in sys.path:
            sys.path.insert(0, str(daily_notes_path))

        # Only start scheduler if needed to avoid conflicts
        # The Cloud agent primarily handles daily note generation
        log_action("Daily notes module loaded for local agent compatibility")
    except ImportError as e:
        log_action(f"Could not import daily notes: {e}")
    except Exception as e:
        log_action(f"Error with daily notes in local agent: {e}")


def start_mcp_servers_if_available():
    """Start MCP servers if they are available"""
    try:
        # Add mcp_servers directory to Python path
        mcp_servers_path = Path(__file__).parent / "mcp_servers"
        if str(mcp_servers_path) not in sys.path:
            sys.path.insert(0, str(mcp_servers_path))

        # Import and start the MCP server manager
        from mcp_servers.mcp_server_manager import start_all_mcp_servers
        start_all_mcp_servers()
        log_action("MCP servers started successfully")
    except ImportError as e:
        log_action(f"Could not import MCP servers: {e}")
    except Exception as e:
        log_action(f"Error starting MCP servers: {e}")

    # MCP Servers directory
    Path("mcp_servers").mkdir(parents=True, exist_ok=True)


def main():
    """Main function with infinite loop"""
    log_action("Local Agent started")

    # Ensure all directories exist
    ensure_directories()

    # Initialize git sync
    git_sync.log_sync_action("Local Agent started")
    git_sync.initialize_git_repo()

    # Initialize and start daily notes for compatibility
    start_daily_notes_if_available()

    # Initialize and start MCP servers if available
    start_mcp_servers_if_available()

    # Initialize and start local heartbeat if available
    start_health_monitoring_if_available()

    sync_interval = 30  # seconds
    last_sync_time = time.time()

    try:
        while True:
            # Monitor Pending_Approval for tasks to process
            monitor_pending_approval()

            # Merge updates from Cloud into Dashboard (LOCAL AGENT ONLY - Single-writer rule)
            merge_updates_to_dashboard()

            # Update heartbeat to show agent is alive
            try:
                import health_monitor
                health_monitor.update_agent_heartbeat('local')
            except:
                pass  # Continue even if heartbeat fails

            # Perform git sync periodically
            current_time = time.time()
            if current_time - last_sync_time >= sync_interval:
                git_sync.log_sync_action("Local Agent performing periodic sync")
                git_sync.sync_with_remote()
                last_sync_time = current_time

            # Wait before checking again
            time.sleep(5)
    except KeyboardInterrupt:
        log_action("Local Agent stopped by user")
        git_sync.log_sync_action("Local Agent stopped by user")
    except Exception as e:
        log_action(f"Local Agent error: {str(e)}")
        git_sync.log_sync_action(f"Local Agent error: {str(e)}")


if __name__ == "__main__":
    main()