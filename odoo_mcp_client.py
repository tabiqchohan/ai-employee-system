"""
Odoo MCP Client Module
Handles communication between AI Employee agents and Odoo via MCP
"""
import os
import json
import requests
from datetime import datetime
from pathlib import Path
import mcp_client


class OdooMCPClient:
    """
    MCP Client for Odoo integration
    Handles both Cloud (draft) and Local (execution) operations through Communication MCP Server
    """
    def __init__(self, mcp_type="local"):
        """
        Initialize Odoo MCP client
        :param mcp_type: "cloud" for draft-only operations, "local" for execution
        """
        self.mcp_type = mcp_type

        # Use the communication server for accounting operations
        self.communication_url = os.getenv('MCP_COMMUNICATION_URL', 'http://localhost:8002')

        self.api_key = os.getenv(f'MCP_{mcp_type.upper()}_API_KEY', '')
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}' if self.api_key else ''
        }

    def _make_request(self, method, params):
        """
        Make HTTP request to Communication MCP server for accounting operations
        """
        payload = {
            "method": method,
            "params": params
        }

        try:
            response = requests.post(self.communication_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            mcp_client.log_mcp_action(f"Odoo MCP {self.mcp_type} request failed: {e}", "Odoo")
            return None

    # Cloud MCP methods - DRAFT ONLY for Odoo
    def draft_invoice(self, customer_id, lines, date=None, description=""):
        """
        Cloud MCP: Draft an invoice in Odoo (draft only, no posting)
        """
        if self.mcp_type != "cloud":
            raise ValueError("This method is only available for Cloud MCP")

        params = {
            "task_id": f"invoice_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "customer_id": customer_id,
            "lines": lines,  # List of {"product_id": id, "quantity": qty, "price_unit": price}
            "date": date or datetime.now().strftime("%Y-%m-%d"),
            "description": description,
            "timestamp": datetime.now().isoformat()
        }

        return self._make_request('draft_accounting_entry', params)

    def draft_payment(self, partner_id, amount, journal_id, date=None, description=""):
        """
        Cloud MCP: Draft a payment in Odoo (draft only, no posting)
        """
        if self.mcp_type != "cloud":
            raise ValueError("This method is only available for Cloud MCP")

        params = {
            "task_id": f"payment_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "partner_id": partner_id,
            "amount": amount,
            "journal_id": journal_id,
            "date": date or datetime.now().strftime("%Y-%m-%d"),
            "description": description,
            "timestamp": datetime.now().isoformat()
        }

        return self._make_request('draft_accounting_entry', params)

    def draft_account_move(self, journal_id, lines, date=None, description=""):
        """
        Cloud MCP: Draft an account move in Odoo (draft only, no posting)
        """
        if self.mcp_type != "cloud":
            raise ValueError("This method is only available for Cloud MCP")

        params = {
            "task_id": f"move_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "journal_id": journal_id,
            "lines": lines,  # List of {"account_id": id, "debit": amount, "credit": amount, "partner_id": id}
            "date": date or datetime.now().strftime("%Y-%m-%d"),
            "description": description,
            "timestamp": datetime.now().isoformat()
        }

        return self._make_request('draft_accounting_entry', params)

    # Local MCP methods - EXECUTE ONLY for Odoo
    def post_invoice(self, invoice_id):
        """
        Local MCP: Post a draft invoice in Odoo
        """
        if self.mcp_type != "local":
            raise ValueError("This method is only available for Local MCP")

        params = {
            "task_id": invoice_id,
            "transaction_type": "invoice",
            "timestamp": datetime.now().isoformat()
        }

        return self._make_request('execute_accounting_entry', params)

    def post_payment(self, payment_id):
        """
        Local MCP: Post a payment in Odoo
        """
        if self.mcp_type != "local":
            raise ValueError("This method is only available for Local MCP")

        params = {
            "task_id": payment_id,
            "transaction_type": "payment",
            "timestamp": datetime.now().isoformat()
        }

        return self._make_request('execute_accounting_entry', params)

    def post_account_move(self, move_id):
        """
        Local MCP: Post an account move in Odoo
        """
        if self.mcp_type != "local":
            raise ValueError("This method is only available for Local MCP")

        params = {
            "task_id": move_id,
            "transaction_type": "account_move",
            "timestamp": datetime.now().isoformat()
        }

        return self._make_request('execute_accounting_entry', params)

    def get_pending_entries(self):
        """
        Get pending accounting entries from MCP server
        """
        params = {}
        return self._make_request('get_pending_tasks', params)

    def update_entry_status(self, entry_id, status, details=None):
        """
        Update accounting entry status in MCP server
        """
        params = {
            "task_id": entry_id,
            "status": status,
            "details": details or {},
            "timestamp": datetime.now().isoformat()
        }

        return self._make_request('update_task_status', params)

    def get_draft_invoices(self):
        """
        Get draft invoices from system
        """
        # This would need to be implemented in the actual Communication MCP server
        # For now, return a placeholder response
        params = {
            "task_type": "invoice",
            "status": "draft"
        }

        return self._make_request('get_task_plan', params)

    def get_draft_payments(self):
        """
        Get draft payments from system
        """
        # This would need to be implemented in the actual Communication MCP server
        # For now, return a placeholder response
        params = {
            "task_type": "payment",
            "status": "draft"
        }

        return self._make_request('get_task_plan', params)

    def get_draft_moves(self):
        """
        Get draft account moves from system
        """
        # This would need to be implemented in the actual Communication MCP server
        # For now, return a placeholder response
        params = {
            "task_type": "account_move",
            "status": "draft"
        }

        return self._make_request('get_task_plan', params)


def create_odoo_cloud_mcp_client():
    """
    Create and return an Odoo Cloud MCP client (draft-only operations)
    """
    return OdooMCPClient("cloud")


def create_odoo_local_mcp_client():
    """
    Create and return an Odoo Local MCP client (execution operations)
    """
    return OdooMCPClient("local")